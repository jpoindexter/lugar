"""
Scraper Manager - orchestrates all apartment scrapers.

Manages concurrent scraping, deduplication, and database persistence.
"""

import asyncio
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from src.config import scrapers_config
from src.database import Listing, ScrapingRun, get_db_session
from src.logging_config import get_logger, log_scraping_event
from src.metrics import record_scraping_run

from .fotocasa import FotocasaScraper
from .habitaclia import HabitacliaScraper
from .idealista import IdealistaScraper


logger = get_logger(__name__)


class ScraperManager:
    """Manages all scrapers and coordinates their execution."""

    def __init__(self):
        """Initialize scraper manager with all available scrapers."""
        self.scrapers = {
            "idealista": IdealistaScraper,
            "fotocasa": FotocasaScraper,
            "habitaclia": HabitacliaScraper,
        }
        self.logger = logger

    def get_enabled_scrapers(self) -> list[str]:
        """
        Get list of enabled scrapers from configuration.

        Returns:
            List of enabled scraper names
        """
        enabled = []
        for source in scrapers_config.sources:
            if source.get("enabled", False):
                enabled.append(source["name"])
        return enabled

    async def run_scraper(
        self, scraper_name: str, max_pages: int = 3
    ) -> dict:
        """
        Run a single scraper and return results.

        Args:
            scraper_name: Name of scraper to run
            max_pages: Maximum pages to scrape

        Returns:
            Dict with scraping results and statistics
        """
        if scraper_name not in self.scrapers:
            self.logger.error("scraper_not_found", scraper=scraper_name)
            return {
                "scraper": scraper_name,
                "success": False,
                "error": "Scraper not found",
                "listings": [],
            }

        start_time = datetime.now(timezone.utc)
        scraper_class = self.scrapers[scraper_name]

        try:
            self.logger.info("scraper_starting", scraper=scraper_name, max_pages=max_pages)

            # Initialize and run scraper
            scraper = scraper_class()
            listings = await scraper.scrape(max_pages=max_pages)

            # Calculate duration
            duration = (datetime.now(timezone.utc) - start_time).total_seconds()

            # Log results
            log_scraping_event(
                self.logger,
                "completed",
                scraper_name,
                listings_found=len(listings),
                duration=duration,
            )

            return {
                "scraper": scraper_name,
                "success": True,
                "listings": listings,
                "count": len(listings),
                "duration": duration,
                "pages_scraped": max_pages,
            }

        except Exception as e:
            duration = (datetime.now(timezone.utc) - start_time).total_seconds()
            self.logger.error(
                "scraper_failed",
                scraper=scraper_name,
                error=str(e),
                duration=duration,
            )

            log_scraping_event(
                self.logger,
                "failed",
                scraper_name,
                listings_found=0,
                duration=duration,
                error=str(e),
            )

            return {
                "scraper": scraper_name,
                "success": False,
                "error": str(e),
                "listings": [],
                "count": 0,
                "duration": duration,
            }

    def _deduplicate_listings(self, all_listings: list[Listing]) -> list[Listing]:
        """
        Deduplicate listings across sources.

        Uses external_id to identify duplicates. If same listing appears
        from multiple sources, keeps the one from highest priority source.

        Args:
            all_listings: All scraped listings

        Returns:
            Deduplicated list of listings
        """
        seen = {}  # external_id -> listing
        priority_order = ["idealista", "fotocasa", "habitaclia"]

        for listing in all_listings:
            # Create a composite key without source prefix for deduplication
            # Example: "idealista_12345" and "fotocasa_12345" should be same listing
            base_id = listing.external_id.split("_", 1)[-1] if "_" in listing.external_id else listing.external_id

            # Also check by URL if available
            url_key = listing.url if listing.url else None

            # Create dedup key
            dedup_key = f"{base_id}_{url_key}" if url_key else base_id

            if dedup_key in seen:
                # Keep listing from higher priority source
                existing = seen[dedup_key]
                existing_priority = priority_order.index(existing.source) if existing.source in priority_order else 999
                current_priority = priority_order.index(listing.source) if listing.source in priority_order else 999

                if current_priority < existing_priority:
                    seen[dedup_key] = listing
                    self.logger.debug(
                        "listing_replaced",
                        dedup_key=dedup_key,
                        old_source=existing.source,
                        new_source=listing.source,
                    )
            else:
                seen[dedup_key] = listing

        deduplicated = list(seen.values())
        self.logger.info(
            "deduplication_complete",
            original_count=len(all_listings),
            deduplicated_count=len(deduplicated),
            duplicates_removed=len(all_listings) - len(deduplicated),
        )

        return deduplicated

    async def save_listings(self, listings: list[Listing]) -> dict[str, int]:
        """
        Save listings to database with deduplication.

        Args:
            listings: List of listings to save

        Returns:
            Dict with counts of new, updated, and skipped listings
        """
        new_count = 0
        updated_count = 0
        skipped_count = 0

        with get_db_session() as session:
            for listing in listings:
                try:
                    # Check if listing already exists
                    existing = (
                        session.query(Listing)
                        .filter(Listing.external_id == listing.external_id)
                        .first()
                    )

                    if existing:
                        # Update existing listing
                        existing.price = listing.price
                        existing.size = listing.size
                        existing.title = listing.title
                        existing.is_active = True
                        existing.last_seen_at = datetime.now(timezone.utc)
                        updated_count += 1

                        self.logger.debug(
                            "listing_updated",
                            external_id=listing.external_id,
                            source=listing.source,
                        )
                    else:
                        # Insert new listing
                        session.add(listing)
                        new_count += 1

                        self.logger.debug(
                            "listing_created",
                            external_id=listing.external_id,
                            source=listing.source,
                        )

                except IntegrityError as e:
                    session.rollback()
                    skipped_count += 1
                    self.logger.warning(
                        "listing_duplicate",
                        external_id=listing.external_id,
                        error=str(e),
                    )

            session.commit()

        self.logger.info(
            "listings_saved",
            new=new_count,
            updated=updated_count,
            skipped=skipped_count,
        )

        return {
            "new": new_count,
            "updated": updated_count,
            "skipped": skipped_count,
        }

    async def create_scraping_run_record(
        self, scraper_name: str, result: dict
    ) -> None:
        """
        Create a ScrapingRun record for tracking history.

        Args:
            scraper_name: Name of scraper
            result: Result dict from run_scraper()
        """
        with get_db_session() as session:
            run = ScrapingRun(
                source=scraper_name,
                status="success" if result["success"] else "failed",
                started_at=datetime.now(timezone.utc),
                completed_at=datetime.now(timezone.utc),
                duration_seconds=result.get("duration", 0.0),
                listings_found=result.get("count", 0),
                new_listings=0,  # Will be updated after save_listings
                updated_listings=0,
                pages_scraped=result.get("pages_scraped", 0),
                error_message=result.get("error"),
            )
            session.add(run)
            session.commit()

    async def run_all(self, max_pages: int = 3) -> dict:
        """
        Run all enabled scrapers concurrently.

        Args:
            max_pages: Maximum pages per scraper

        Returns:
            Dict with aggregated results from all scrapers
        """
        enabled_scrapers = self.get_enabled_scrapers()

        if not enabled_scrapers:
            self.logger.warning("no_enabled_scrapers")
            return {
                "success": False,
                "error": "No enabled scrapers found",
                "scrapers_run": 0,
                "total_listings": 0,
            }

        self.logger.info(
            "scraping_job_starting",
            scrapers=enabled_scrapers,
            count=len(enabled_scrapers),
        )

        # Run scrapers concurrently
        tasks = [
            self.run_scraper(scraper_name, max_pages)
            for scraper_name in enabled_scrapers
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect all listings
        all_listings = []
        successful_scrapers = 0

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                scraper_name = enabled_scrapers[i]
                self.logger.error(
                    "scraper_exception",
                    scraper=scraper_name,
                    error=str(result),
                )
                # Create failed scraping run record
                await self.create_scraping_run_record(
                    scraper_name,
                    {
                        "success": False,
                        "error": str(result),
                        "count": 0,
                        "duration": 0,
                        "pages_scraped": 0,
                    },
                )
            elif result["success"]:
                successful_scrapers += 1
                all_listings.extend(result["listings"])
                # Create successful scraping run record
                await self.create_scraping_run_record(
                    result["scraper"], result
                )

        # Deduplicate listings
        deduplicated_listings = self._deduplicate_listings(all_listings)

        # Save to database
        save_results = await self.save_listings(deduplicated_listings)

        # Record metrics
        record_scraping_run(
            source="all",
            duration=sum(r.get("duration", 0) for r in results if isinstance(r, dict)),
            pages_scraped=sum(
                r.get("pages_scraped", 0) for r in results if isinstance(r, dict)
            ),
            listings_found=len(all_listings),
            new_listings=save_results["new"],
        )

        self.logger.info(
            "scraping_job_complete",
            scrapers_run=len(enabled_scrapers),
            successful=successful_scrapers,
            total_listings=len(all_listings),
            deduplicated=len(deduplicated_listings),
            new_listings=save_results["new"],
            updated_listings=save_results["updated"],
        )

        return {
            "success": True,
            "scrapers_run": len(enabled_scrapers),
            "successful_scrapers": successful_scrapers,
            "total_listings": len(all_listings),
            "deduplicated_listings": len(deduplicated_listings),
            "new_listings": save_results["new"],
            "updated_listings": save_results["updated"],
            "skipped_listings": save_results["skipped"],
        }
