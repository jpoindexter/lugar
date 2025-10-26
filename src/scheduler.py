"""
APScheduler setup for Lugar scraping jobs.

This module configures and runs scheduled scraping jobs using APScheduler.
Jobs run in the background and can be monitored via logs and metrics.
"""

import asyncio
import signal
import sys
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.config import scrapers_config, settings
from src.database import ScrapingRun, get_db_session, health_check
from src.logging_config import get_logger, log_scraping_event
from src.sentry_config import init_sentry

logger = get_logger(__name__)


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

    async def run_all_scrapers(self):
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

            # TODO: Import and run scrapers when implemented
            # For now, just log that we would run them
            for scraper_name in enabled_scrapers:
                self.logger.info("would_run_scraper", scraper=scraper_name)

                # Create scraping run record
                with next(get_db_session()) as session:
                    run = ScrapingRun(
                        source=scraper_name,
                        status="success",
                        started_at=datetime.utcnow(),
                        completed_at=datetime.utcnow(),
                        duration_seconds=0.0,
                        listings_found=0,
                        new_listings=0,
                        updated_listings=0,
                        pages_scraped=0,
                    )
                    session.add(run)
                    session.commit()

            self.logger.info("scraping_job_completed", scrapers=len(enabled_scrapers))

        except Exception as e:
            self.logger.error("scraping_job_failed", error=str(e))

    def start(self):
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
            next_run_time=datetime.now(),  # Run immediately on startup
        )

        self.logger.info(
            "scraping_job_scheduled",
            interval_minutes=interval_minutes,
        )

        # Start scheduler
        self.scheduler.start()
        self.is_running = True

        self.logger.info("scheduler_started")

    def stop(self):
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
        def signal_handler(signum, frame):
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


async def main():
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
