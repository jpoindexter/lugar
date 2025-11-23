"""
APScheduler setup for Lugar scraping jobs.

This module configures and runs scheduled scraping jobs using APScheduler.
Jobs run in the background and can be monitored via logs and metrics.
"""

import asyncio
import signal
import sys
import types
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.ai.filter import get_filter_agent
from src.config import scrapers_config, settings
from src.database import Listing, get_db_session, health_check
from src.logging_config import get_logger
from src.sentry_config import init_sentry
from src.telegram.notifier import get_notifier


logger = get_logger(__name__)

# Constants
SCORING_BATCH_SIZE = 50


class ScraperScheduler:
    """
    Scheduler for scraping jobs.

    Manages periodic scraping runs using APScheduler.
    """

    def __init__(self):
        """Initialize scheduler."""
        self.scheduler = AsyncIOScheduler(timezone="UTC")
        self.is_running = False
        self.logger = logger

    async def run_all_scrapers(self) -> None:
        """
        Run all enabled scrapers.

        This is the main job that gets scheduled.
        """
        self.logger.info("scraping_job_started")

        try:
            # Check database connection
            if not health_check():
                self.logger.error("database_unavailable")
                return

            enabled_scrapers = scrapers_config.get_enabled_scrapers()

            if not enabled_scrapers:
                self.logger.warning("no_scrapers_enabled")
                return

            self.logger.info(
                "running_scrapers",
                count=len(enabled_scrapers),
                scrapers=enabled_scrapers,
            )

            # Run all scrapers via ScraperManager
            from src.scrapers.manager import ScraperManager

            manager = ScraperManager()
            result = await manager.run_all(max_pages=settings.SCRAPE_PAGES_PER_SOURCE)

            self.logger.info(
                "scraping_job_completed",
                scrapers_run=result.get("scrapers_run", 0),
                new_listings=result.get("new_listings", 0),
                updated_listings=result.get("updated_listings", 0),
            )

            # Score new listings with AI and send notifications
            if result.get("new_listings", 0) > 0:
                await self._score_and_notify_new_listings()

        except Exception as e:
            self.logger.error("scraping_job_failed", error=str(e))

    async def _score_and_notify_new_listings(self) -> None:
        """
        Score new unscored listings with AI and send notifications.

        Gets all listings without AI scores, scores them, updates database,
        and sends Telegram notifications for high-scoring listings.
        """
        self.logger.info("ai_scoring_starting")

        filter_agent = get_filter_agent()
        notifier = get_notifier()
        scored_count = 0
        notified_count = 0

        try:
            # Get unscored listings
            with get_db_session() as session:
                unscored = (
                    session.query(Listing)
                    .filter(Listing.ai_score.is_(None))
                    .filter(Listing.is_active == True)  # noqa: E712
                    .order_by(Listing.created_at.desc())
                    .limit(SCORING_BATCH_SIZE)  # Process in batches
                    .all()
                )

                if not unscored:
                    self.logger.info("no_unscored_listings")
                    return

                self.logger.info("scoring_listings", count=len(unscored))

                for listing in unscored:
                    try:
                        # Score with AI
                        result = filter_agent.score_listing(listing)

                        # Update listing in database
                        listing.ai_score = result["score"]
                        listing.ai_reasoning = result["reasoning"]
                        listing.ai_pros = result["pros"]
                        listing.ai_cons = result["cons"]
                        listing.ai_red_flags = result["red_flags"]
                        listing.ai_analyzed_at = datetime.now(timezone.utc)

                        scored_count += 1

                        self.logger.debug(
                            "listing_scored",
                            listing_id=listing.id,
                            score=result["score"],
                        )

                        # Send notification if score meets threshold
                        if result["score"] >= settings.NOTIFICATION_THRESHOLD:
                            success = await notifier.send_listing_notification(
                                listing=listing,
                                score=result["score"],
                                reasoning=result["reasoning"],
                            )
                            if success:
                                notified_count += 1

                    except Exception as e:
                        self.logger.error(
                            "listing_scoring_failed",
                            listing_id=listing.id,
                            error=str(e),
                        )
                        continue

                # Commit all updates
                session.commit()

            self.logger.info(
                "ai_scoring_completed",
                scored=scored_count,
                notified=notified_count,
            )

        except Exception as e:
            self.logger.error("ai_scoring_failed", error=str(e))

    def start(self) -> None:
        """
        Start the scheduler.

        Sets up scheduled jobs and starts the scheduler.
        """
        self.logger.info("scheduler_starting")

        # Initialize Sentry
        init_sentry()

        # Check database connection
        if not health_check():
            self.logger.error("database_connection_failed")
            raise RuntimeError("Database connection failed - cannot start scheduler")

        # Add scraping job
        interval_minutes = settings.SCRAPE_INTERVAL_MINUTES
        self.scheduler.add_job(
            self.run_all_scrapers,
            trigger=IntervalTrigger(minutes=interval_minutes),
            id="scraping_job",
            name="Run all enabled scrapers",
            replace_existing=True,
            next_run_time=datetime.now(timezone.utc),  # Run immediately on startup
        )

        self.logger.info(
            "scraping_job_scheduled",
            interval_minutes=interval_minutes,
        )

        # Start scheduler
        self.scheduler.start()
        self.is_running = True

        self.logger.info("scheduler_started")

    def stop(self) -> None:
        """Stop the scheduler gracefully."""
        if self.is_running:
            self.logger.info("scheduler_stopping")
            self.scheduler.shutdown(wait=True)
            self.is_running = False
            self.logger.info("scheduler_stopped")

    async def run_forever(self):
        """
        Run scheduler indefinitely.

        Blocks until interrupted by SIGINT or SIGTERM.
        """

        # Setup signal handlers
        def signal_handler(signum: int, _frame: types.FrameType | None) -> None:
            self.logger.info("shutdown_signal_received", signal=signum)
            self.stop()
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        self.logger.info("scheduler_running", press_ctrl_c_to_stop=True)

        try:
            # Keep running until interrupted
            while self.is_running:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("keyboard_interrupt")
            self.stop()


async def main() -> None:
    """
    Main entry point for scheduler.

    Creates and starts the scheduler, then runs forever.
    """
    logger.info(
        "lugar_scheduler_starting",
        environment=settings.ENVIRONMENT,
        scrape_interval=settings.SCRAPE_INTERVAL_MINUTES,
    )

    scheduler = ScraperScheduler()
    scheduler.start()

    await scheduler.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
