"""
Telegram notification service.

Sends notifications about new high-scoring listings to Telegram.
"""

from datetime import datetime, timezone
from html import escape

from src.config import settings
from src.database import Listing, Notification, get_db_session
from src.logging_config import get_logger
from telegram import Bot
from telegram.constants import ParseMode


# Constants
SCORE_EXCELLENT = 90
SCORE_GOOD = 80
SCORE_ACCEPTABLE = 70
MAX_REASONING_LENGTH = 200

logger = get_logger(__name__)


class TelegramNotifier:
    """
    Service for sending Telegram notifications about listings.

    Handles message formatting, sending, and tracking in database.
    """

    def __init__(self):
        """Initialize notifier with bot instance."""
        self.bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
        self.chat_id = settings.TELEGRAM_CHAT_ID
        self.logger = logger

    async def send_listing_notification(
        self, listing: Listing, score: int, reasoning: str = ""
    ) -> bool:
        """
        Send notification about a new high-scoring listing.

        Args:
            listing: Listing to notify about
            score: AI score (0-100)
            reasoning: AI reasoning for the score

        Returns:
            True if sent successfully, False otherwise
        """
        self.logger.info(
            "sending_notification",
            listing_id=listing.id,
            score=score,
        )

        try:
            # Format message
            message = self._format_listing_message(listing, score, reasoning)

            # Send message
            result = await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=False,
            )

            # Record notification in database
            self._record_notification(
                listing_id=listing.id,
                telegram_message_id=str(result.message_id),
                status="sent",
            )

            self.logger.info(
                "notification_sent",
                listing_id=listing.id,
                message_id=result.message_id,
            )

            return True

        except Exception as e:
            self.logger.error(
                "notification_failed",
                listing_id=listing.id,
                error=str(e),
            )

            # Record failed notification
            self._record_notification(
                listing_id=listing.id,
                telegram_message_id=None,
                status="failed",
                error_message=str(e),
            )

            return False

    async def send_photo_notification(
        self, listing: Listing, score: int, reasoning: str = ""
    ) -> bool:
        """
        Send notification with listing photo.

        Args:
            listing: Listing to notify about
            score: AI score (0-100)
            reasoning: AI reasoning for the score

        Returns:
            True if sent successfully, False otherwise
        """
        # Get first photo URL if available
        photos = listing.photos or []
        if not photos:
            # Fall back to text-only notification
            return await self.send_listing_notification(listing, score, reasoning)

        try:
            message = self._format_listing_message(listing, score, reasoning)

            result = await self.bot.send_photo(
                chat_id=self.chat_id,
                photo=photos[0],
                caption=message,
                parse_mode=ParseMode.HTML,
            )

            self._record_notification(
                listing_id=listing.id,
                telegram_message_id=str(result.message_id),
                status="sent",
            )

            self.logger.info(
                "photo_notification_sent",
                listing_id=listing.id,
                message_id=result.message_id,
            )

            return True

        except Exception as e:
            self.logger.warning(
                "photo_notification_failed_trying_text",
                listing_id=listing.id,
                error=str(e),
            )
            # Fall back to text-only
            return await self.send_listing_notification(listing, score, reasoning)

    def _format_listing_message(self, listing: Listing, score: int, reasoning: str = "") -> str:
        """
        Format listing as Telegram message.

        Args:
            listing: Listing to format
            score: AI score
            reasoning: AI reasoning

        Returns:
            Formatted HTML message
        """
        # Score emoji based on value
        if score >= SCORE_EXCELLENT:
            score_emoji = "🏆"
        elif score >= SCORE_GOOD:
            score_emoji = "⭐"
        elif score >= SCORE_ACCEPTABLE:
            score_emoji = "✅"
        else:
            score_emoji = "📋"

        # Build message
        message_parts = [
            f"{score_emoji} <b>New Listing: {score}/100</b>",
            "",
            f"<b>{escape(listing.title) if listing.title else 'Untitled'}</b>",
            "",
            f"💰 <b>€{listing.price}/month</b>",
        ]

        if listing.size:
            message_parts.append(f"📐 {listing.size}m²")

        if listing.bedrooms:
            message_parts.append(f"🛏️ {listing.bedrooms} bedrooms")

        if listing.neighborhood:
            message_parts.append(f"📍 {escape(listing.neighborhood)}")

        if listing.floor:
            message_parts.append(f"🏢 Floor: {escape(str(listing.floor))}")

        # Add features if present
        features = listing.features or {}
        feature_labels = []
        if features.get("elevator"):
            feature_labels.append("🛗 Elevator")
        if features.get("balcony"):
            feature_labels.append("🌅 Balcony")
        if features.get("air_conditioning"):
            feature_labels.append("❄️ AC")
        if features.get("furnished"):
            feature_labels.append("🛋️ Furnished")

        if feature_labels:
            message_parts.append(f"Features: {', '.join(feature_labels)}")

        # Add reasoning if provided
        if reasoning:
            safe_reasoning = escape(reasoning[:MAX_REASONING_LENGTH])
            message_parts.extend(
                [
                    "",
                    f"<i>{safe_reasoning}{'...' if len(reasoning) > MAX_REASONING_LENGTH else ''}</i>",
                ]
            )

        # Add link
        safe_url = escape(listing.url) if listing.url else "#"
        message_parts.extend(["", f'🔗 <a href="{safe_url}">View Listing</a>'])

        return "\n".join(message_parts)

    def _record_notification(
        self,
        listing_id: int,
        telegram_message_id: str | None,
        status: str,
        error_message: str | None = None,
    ) -> None:
        """
        Record notification in database.

        Args:
            listing_id: ID of listing notified about
            telegram_message_id: Telegram message ID if sent
            status: Notification status
            error_message: Error message if failed
        """
        try:
            with get_db_session() as session:
                notification = Notification(
                    listing_id=listing_id,
                    notification_type="new_listing",
                    telegram_message_id=telegram_message_id,
                    telegram_chat_id=self.chat_id,
                    status=status,
                    error_message=error_message,
                    sent_at=datetime.now(timezone.utc),
                )
                session.add(notification)
                session.commit()
        except Exception as e:
            self.logger.error(
                "notification_record_failed",
                listing_id=listing_id,
                error=str(e),
            )

    async def send_status_message(self, message: str) -> bool:
        """
        Send a status message to the chat.

        Args:
            message: Status message text

        Returns:
            True if sent successfully
        """
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=ParseMode.HTML,
            )
            return True
        except Exception as e:
            self.logger.error("status_message_failed", error=str(e))
            return False


def get_notifier() -> TelegramNotifier:
    """
    Get TelegramNotifier instance.

    Returns:
        TelegramNotifier instance
    """
    return TelegramNotifier()
