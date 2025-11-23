"""
Telegram bot for Lugar apartment finder.

Provides commands for controlling the scraper and viewing status.
"""

import asyncio
from datetime import datetime, timezone
from html import escape

from sqlalchemy import func

from src.config import preferences, scrapers_config, settings
from src.database import Listing, Notification, ScrapingRun, get_db_session
from src.logging_config import get_logger
from src.sentry_config import init_sentry
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes


logger = get_logger(__name__)


class LugarBot:
    """
    Telegram bot for apartment finding assistant.

    Provides commands for status, settings, and control.
    """

    def __init__(self):
        """Initialize bot with handlers."""
        self.application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
        self.logger = logger
        self._setup_handlers()

    def _setup_handlers(self) -> None:
        """Set up command handlers."""
        handlers = [
            CommandHandler("start", self.cmd_start),
            CommandHandler("help", self.cmd_help),
            CommandHandler("status", self.cmd_status),
            CommandHandler("stats", self.cmd_stats),
            CommandHandler("settings", self.cmd_settings),
            CommandHandler("recent", self.cmd_recent),
            CommandHandler("top", self.cmd_top),
        ]

        for handler in handlers:
            self.application.add_handler(handler)

        # Error handler
        self.application.add_error_handler(self.error_handler)

    async def cmd_start(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /start command.

        Args:
            update: Telegram update
            context: Callback context
        """
        if not update.message:
            return

        message = (
            "👋 <b>Welcome to Lugar!</b>\n\n"
            "I'm your Barcelona apartment hunting assistant. "
            "I'll notify you when great apartments matching your criteria become available.\n\n"
            "<b>Commands:</b>\n"
            "/status - Current scraper status\n"
            "/stats - Statistics overview\n"
            "/recent - Recent listings\n"
            "/top - Top scored listings\n"
            "/settings - View preferences\n"
            "/help - Show all commands"
        )
        await update.message.reply_html(message)

    async def cmd_help(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /help command.

        Args:
            update: Telegram update
            context: Callback context
        """
        if not update.message:
            return

        message = (
            "📚 <b>Lugar Commands</b>\n\n"
            "<b>Information:</b>\n"
            "/status - Scraper and system status\n"
            "/stats - Listings and notification statistics\n"
            "/settings - Current search preferences\n\n"
            "<b>Listings:</b>\n"
            "/recent - Last 5 listings found\n"
            "/top - Top 5 scored listings\n\n"
            "<b>About:</b>\n"
            "Lugar scrapes Barcelona apartment listings every "
            f"{settings.SCRAPE_INTERVAL_MINUTES} minutes and notifies you "
            f"when listings score ≥{settings.NOTIFICATION_THRESHOLD}/100."
        )
        await update.message.reply_html(message)

    async def cmd_status(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /status command.

        Args:
            update: Telegram update
            context: Callback context
        """
        if not update.message:
            return

        try:
            with get_db_session() as session:
                # Get last scraping run
                last_run = (
                    session.query(ScrapingRun).order_by(ScrapingRun.started_at.desc()).first()
                )

                # Get total listings count
                total_listings = session.query(Listing).count()
                active_listings = (
                    session.query(Listing)
                    .filter(Listing.is_active == True)  # noqa: E712
                    .count()
                )
        except Exception as e:
            self.logger.error("cmd_status_db_error", error=str(e))
            await update.message.reply_html("❌ Database connection error. Check if database is running.")
            return

        # Format status message
        enabled = scrapers_config.get_enabled_scrapers()

        status_parts = [
            "📊 <b>Lugar Status</b>\n",
            f"<b>Scrapers:</b> {', '.join(enabled) if enabled else 'None enabled'}",
            f"<b>Interval:</b> Every {settings.SCRAPE_INTERVAL_MINUTES} minutes",
            f"<b>Notification threshold:</b> {settings.NOTIFICATION_THRESHOLD}/100\n",
            f"<b>Total listings:</b> {total_listings}",
            f"<b>Active listings:</b> {active_listings}",
        ]

        if last_run:
            time_ago = datetime.now(timezone.utc) - last_run.started_at
            minutes_ago = int(time_ago.total_seconds() / 60)

            status_parts.extend(
                [
                    "",
                    f"<b>Last run:</b> {minutes_ago} minutes ago",
                    f"<b>Status:</b> {last_run.status}",
                    f"<b>New listings:</b> {last_run.new_listings or 0}",
                ]
            )

        await update.message.reply_html("\n".join(status_parts))

    async def cmd_stats(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /stats command.

        Args:
            update: Telegram update
            context: Callback context
        """
        if not update.message:
            return

        try:
            with get_db_session() as session:
                # Get statistics
                total = session.query(Listing).count()
                with_score = session.query(Listing).filter(Listing.ai_score.isnot(None)).count()
                high_score = (
                    session.query(Listing)
                    .filter(Listing.ai_score >= settings.NOTIFICATION_THRESHOLD)
                    .count()
                )
                notifications_sent = session.query(Notification).count()

                # Get average score
                avg_score = (
                    session.query(func.avg(Listing.ai_score))
                    .filter(Listing.ai_score.isnot(None))
                    .scalar()
                ) or 0
        except Exception as e:
            self.logger.error("cmd_stats_db_error", error=str(e))
            await update.message.reply_html("❌ Database connection error. Check if database is running.")
            return

        message = (
            "📈 <b>Statistics</b>\n\n"
            f"<b>Total listings:</b> {total}\n"
            f"<b>Scored listings:</b> {with_score}\n"
            f"<b>High score (≥{settings.NOTIFICATION_THRESHOLD}):</b> {high_score}\n"
            f"<b>Average score:</b> {avg_score:.1f}\n"
            f"<b>Notifications sent:</b> {notifications_sent}"
        )
        await update.message.reply_html(message)

    async def cmd_settings(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /settings command.

        Args:
            update: Telegram update
            context: Callback context
        """
        if not update.message:
            return

        neighborhoods = ", ".join(preferences.neighborhoods) if preferences.neighborhoods else "Any"
        required = (
            ", ".join(preferences.required_features) if preferences.required_features else "None"
        )
        preferred = (
            ", ".join(preferences.preferred_features) if preferences.preferred_features else "None"
        )

        message = (
            "⚙️ <b>Search Preferences</b>\n\n"
            f"<b>Price:</b> €{preferences.price_min} - €{preferences.price_max}\n"
            f"<b>Size:</b> ≥{preferences.size_min}m²\n"
            f"<b>Bedrooms:</b> ≥{preferences.bedrooms_min}\n"
            f"<b>Neighborhoods:</b> {neighborhoods}\n\n"
            f"<b>Required:</b> {required}\n"
            f"<b>Preferred:</b> {preferred}\n\n"
            f"<b>Notification threshold:</b> {preferences.notification_threshold}/100"
        )
        await update.message.reply_html(message)

    async def cmd_recent(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /recent command.

        Args:
            update: Telegram update
            context: Callback context
        """
        if not update.message:
            return

        try:
            with get_db_session() as session:
                listings = session.query(Listing).order_by(Listing.created_at.desc()).limit(5).all()
        except Exception as e:
            self.logger.error("cmd_recent_db_error", error=str(e))
            await update.message.reply_html("❌ Database connection error. Check if database is running.")
            return

        if not listings:
            await update.message.reply_html("📭 No listings found yet.")
            return

        message_parts = ["🏠 <b>Recent Listings</b>\n"]

        for listing in listings:
            score_str = f"{listing.ai_score}/100" if listing.ai_score else "Not scored"
            safe_url = escape(listing.url) if listing.url else "#"
            message_parts.append(
                f"\n<b>€{listing.price}/month</b> - {listing.size or '?'}m² - {escape(listing.neighborhood) if listing.neighborhood else 'Unknown'}\n"
                f"Score: {score_str}\n"
                f'<a href="{safe_url}">View</a>'
            )

        await update.message.reply_html("\n".join(message_parts), disable_web_page_preview=True)

    async def cmd_top(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /top command.

        Args:
            update: Telegram update
            context: Callback context
        """
        if not update.message:
            return

        try:
            with get_db_session() as session:
                listings = (
                    session.query(Listing)
                    .filter(Listing.ai_score.isnot(None))
                    .order_by(Listing.ai_score.desc())
                    .limit(5)
                    .all()
                )
        except Exception as e:
            self.logger.error("cmd_top_db_error", error=str(e))
            await update.message.reply_html("❌ Database connection error. Check if database is running.")
            return

        if not listings:
            await update.message.reply_html("📭 No scored listings yet.")
            return

        message_parts = ["⭐ <b>Top Scored Listings</b>\n"]

        for i, listing in enumerate(listings, 1):
            safe_url = escape(listing.url) if listing.url else "#"
            message_parts.append(
                f"\n{i}. <b>{listing.ai_score}/100</b> - €{listing.price}/month\n"
                f"{listing.size or '?'}m² - {escape(listing.neighborhood) if listing.neighborhood else 'Unknown'}\n"
                f'<a href="{safe_url}">View</a>'
            )

        await update.message.reply_html("\n".join(message_parts), disable_web_page_preview=True)

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle errors in bot.

        Args:
            update: Telegram update
            context: Callback context with error
        """
        self.logger.error(
            "telegram_bot_error",
            error=str(context.error),
        )

    def run(self) -> None:
        """Run the bot with long polling."""
        self.logger.info("telegram_bot_starting")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


async def main() -> None:
    """
    Main entry point for Telegram bot.

    Starts the bot with long polling.
    """
    logger.info(
        "lugar_bot_starting",
        environment=settings.ENVIRONMENT,
    )

    # Initialize Sentry
    init_sentry()

    # Create and run bot
    bot = LugarBot()
    bot.run()


if __name__ == "__main__":
    asyncio.run(main())
