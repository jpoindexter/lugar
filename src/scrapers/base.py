"""
Base scraper class with curl-cffi for anti-bot protection.

This module provides the BaseScraper abstract class that all scrapers inherit from.
Uses curl-cffi for TLS fingerprint spoofing to bypass DataDome and similar anti-bot systems.
"""

import asyncio
import time
from abc import ABC, abstractmethod

from bs4 import BeautifulSoup
from curl_cffi import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config import settings
from src.database import Listing
from src.logging_config import get_logger, log_scraping_event
from src.metrics import record_scraping_run, scraping_errors_total
from src.sentry_config import capture_scraping_error


class ScraperError(Exception):
    """Base exception for scraper errors."""


class AntiBotDetected(ScraperError):
    """Raised when anti-bot protection is detected."""


class ParsingError(ScraperError):
    """Raised when HTML parsing fails."""


class BaseScraper(ABC):
    """
    Abstract base class for all scrapers.

    Provides common functionality:
    - HTTP requests with curl-cffi (TLS fingerprint spoofing)
    - Rate limiting and polite delays
    - Retry logic with exponential backoff
    - Error handling and logging
    - HTML parsing with BeautifulSoup
    """

    # Subclasses must define these
    SOURCE_NAME: str = None  # e.g. "idealista", "fotocasa"
    BASE_URL: str = None  # e.g. "https://www.idealista.com"

    def __init__(self):
        """Initialize scraper with logger and session."""
        if not self.SOURCE_NAME:
            raise ValueError("SOURCE_NAME must be defined in subclass")
        if not self.BASE_URL:
            raise ValueError("BASE_URL must be defined in subclass")

        self.logger = get_logger(f"scraper.{self.SOURCE_NAME}")
        self._last_request_time = 0

    @abstractmethod
    async def scrape(self) -> list[Listing]:
        """
        Scrape listings from source.

        Must be implemented by subclasses.

        Returns:
            List of Listing objects
        """

    @abstractmethod
    def _build_search_url(self, page: int = 1) -> str:
        """
        Build search URL based on user preferences.

        Args:
            page: Page number to scrape

        Returns:
            Full search URL
        """

    @abstractmethod
    def _parse_listing_card(self, card: BeautifulSoup) -> Listing | None:
        """
        Parse a single listing card from search results.

        Args:
            card: BeautifulSoup element representing a listing card

        Returns:
            Listing object or None if parsing fails
        """

    def _get_session_headers(self) -> dict[str, str]:
        """
        Get HTTP headers for requests.

        Returns:
            Dictionary of headers
        """
        return {
            "User-Agent": settings.SCRAPE_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
        }

    async def _polite_delay(self) -> None:
        """
        Implement polite delay between requests.

        Ensures we don't overwhelm the server and stay under the radar.
        """
        elapsed = time.time() - self._last_request_time
        if elapsed < settings.SCRAPE_DELAY_SECONDS:
            await asyncio.sleep(settings.SCRAPE_DELAY_SECONDS - elapsed)
        self._last_request_time = time.time()

    @retry(
        retry=retry_if_exception_type((requests.RequestException, requests.Timeout)),
        stop=stop_after_attempt(settings.SCRAPE_MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=30),
    )
    def _fetch_url(self, url: str, **kwargs) -> requests.Response:
        """
        Fetch URL with curl-cffi and retry logic.

        Args:
            url: URL to fetch
            **kwargs: Additional arguments for requests.get()

        Returns:
            Response object

        Raises:
            AntiBotDetected: If anti-bot protection detected
            ScraperError: On other errors
        """
        self.logger.debug("fetching_url", url=url)

        try:
            # Use curl-cffi with Chrome TLS fingerprint
            response = requests.get(
                url,
                headers=self._get_session_headers(),
                timeout=settings.SCRAPE_TIMEOUT_SECONDS,
                impersonate="chrome110",  # TLS fingerprint
                **kwargs
            )

            # Check for anti-bot detection
            if self._is_blocked(response):
                raise AntiBotDetected(f"Anti-bot protection detected on {self.SOURCE_NAME}")

            response.raise_for_status()
            return response

        except requests.HTTPError as e:
            scraping_errors_total.labels(source=self.SOURCE_NAME, error_type="http_error").inc()
            capture_scraping_error(self.SOURCE_NAME, e, url=url)
            raise ScraperError(f"HTTP error: {e}") from e

        except requests.Timeout as e:
            scraping_errors_total.labels(source=self.SOURCE_NAME, error_type="timeout").inc()
            capture_scraping_error(self.SOURCE_NAME, e, url=url)
            raise ScraperError(f"Request timeout: {e}") from e

        except Exception as e:
            scraping_errors_total.labels(source=self.SOURCE_NAME, error_type="unknown").inc()
            capture_scraping_error(self.SOURCE_NAME, e, url=url)
            raise ScraperError(f"Request failed: {e}") from e

    def _is_blocked(self, response: requests.Response) -> bool:
        """
        Detect if anti-bot protection is blocking us.

        Args:
            response: HTTP response

        Returns:
            True if blocked, False otherwise
        """
        # Check status codes
        if response.status_code in [403, 429]:
            return True

        # Check for common anti-bot indicators in HTML
        text = response.text.lower()
        blocked_indicators = [
            "datadome",  # DataDome
            "captcha",  # CAPTCHA challenge
            "access denied",
            "forbidden",
            "please verify you are human",
            "robot",
            "automated",
        ]

        return any(indicator in text for indicator in blocked_indicators)

    def _parse_html(self, html: str) -> BeautifulSoup:
        """
        Parse HTML with BeautifulSoup.

        Args:
            html: Raw HTML string

        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html, "html.parser")

    def _parse_price(self, price_str: str) -> int | None:
        """
        Parse price string to integer.

        Handles various formats:
        - "1.200€" -> 1200
        - "1,200 EUR" -> 1200
        - "€1200/mes" -> 1200

        Args:
            price_str: Price string

        Returns:
            Price as integer or None if parsing fails
        """
        if not price_str:
            return None

        try:
            # Remove currency symbols and units
            cleaned = price_str.strip()
            for char in ["€", "EUR", "/mes", "/mes", " "]:
                cleaned = cleaned.replace(char, "")

            # Replace thousand separators
            cleaned = cleaned.replace(".", "").replace(",", "")

            return int(cleaned)
        except (ValueError, AttributeError):
            self.logger.warning("price_parse_failed", price_str=price_str)
            return None

    def _parse_size(self, size_str: str) -> int | None:
        """
        Parse size string to integer.

        Handles: "50 m²", "50m2", "50 metros"

        Args:
            size_str: Size string

        Returns:
            Size as integer or None
        """
        if not size_str:
            return None

        try:
            # Extract numbers
            cleaned = size_str.strip()
            for char in ["m²", "m2", "metros", "m", " "]:
                cleaned = cleaned.replace(char, "")

            return int(cleaned)
        except (ValueError, AttributeError):
            self.logger.warning("size_parse_failed", size_str=size_str)
            return None

    async def run(self) -> dict:
        """
        Execute scraping run with metrics and error handling.

        Returns:
            Dictionary with run results
        """
        start_time = time.time()
        log_scraping_event(self.logger, "started", self.SOURCE_NAME)

        try:
            # Scrape listings
            listings = await self.scrape()

            # Calculate metrics
            duration = time.time() - start_time
            success = True

            # Record metrics
            record_scraping_run(
                source=self.SOURCE_NAME,
                duration=duration,
                success=success,
                listings=len(listings),
                pages=1,  # Subclasses can override
            )

            log_scraping_event(
                self.logger,
                "completed",
                self.SOURCE_NAME,
                listings=len(listings),
                duration=duration,
            )

            return {
                "success": True,
                "source": self.SOURCE_NAME,
                "listings": listings,
                "count": len(listings),
                "duration": duration,
            }

        except Exception as e:
            duration = time.time() - start_time
            success = False

            record_scraping_run(
                source=self.SOURCE_NAME,
                duration=duration,
                success=success,
                listings=0,
                pages=0,
            )

            log_scraping_event(
                self.logger,
                "failed",
                self.SOURCE_NAME,
                error=str(e),
                duration=duration,
            )

            capture_scraping_error(self.SOURCE_NAME, e)

            return {
                "success": False,
                "source": self.SOURCE_NAME,
                "error": str(e),
                "duration": duration,
            }
