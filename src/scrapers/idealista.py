"""
Idealista.com scraper for Barcelona apartment listings.

Priority 1 scraper - most reliable source with detailed listings.
"""

from urllib.parse import urlencode

from bs4 import Tag

from src.config import scrapers_config
from src.database import Listing
from src.logging_config import get_logger

from .base import BaseScraper, ParsingError


logger = get_logger(__name__)


class IdealistaScraper(BaseScraper):
    """Scraper for Idealista.com rental listings in Barcelona."""

    SOURCE_NAME = "idealista"
    BASE_URL = "https://www.idealista.com"

    def __init__(self):
        """Initialize Idealista scraper with configuration."""
        super().__init__()

        # Load scraper-specific config
        self.config = self._load_scraper_config()
        self.search_path = self.config["search_path"]
        self.selectors = self.config["selectors"]
        self.filters = self.config.get("filters", {})

        self.logger.info("idealista_scraper_initialized")

    def _load_scraper_config(self) -> dict:
        """Load Idealista configuration from scrapers.json."""
        for source in scrapers_config.sources:
            if source["name"] == self.SOURCE_NAME:
                return source["config"]
        raise ValueError(f"No configuration found for {self.SOURCE_NAME}")

    def _build_search_url(self, page: int = 1) -> str:
        """
        Build Idealista search URL with filters.

        Args:
            page: Page number (1-indexed)

        Returns:
            Complete search URL with filters
        """
        # Base URL
        url = f"{self.BASE_URL}{self.search_path}"

        # Add pagination if not first page
        if page > 1:
            url += f"pagina-{page}.htm"

        # Add query parameters from filters
        params = {}
        if self.filters:
            # Idealista uses specific filter format
            if "min_price" in self.filters:
                params["minPrice"] = self.filters["min_price"]
            if "max_price" in self.filters:
                params["maxPrice"] = self.filters["max_price"]
            if "min_size" in self.filters:
                params["minSize"] = self.filters["min_size"]
            if "max_size" in self.filters:
                params["maxSize"] = self.filters["max_size"]
            if "min_bedrooms" in self.filters:
                params["minBedrooms"] = self.filters["min_bedrooms"]

        if params:
            url += "?" + urlencode(params)

        self.logger.debug("build_idealista_url", url=url, page=page)
        return url

    def _parse_listing_card(self, card: Tag) -> Listing | None:
        """
        Parse a single Idealista listing card into Listing object.

        Args:
            card: BeautifulSoup Tag for listing card

        Returns:
            Listing object or None if parsing fails
        """
        try:
            # Extract external ID from data attribute or URL
            external_id = card.get("data-adid")
            if not external_id:
                # Try to extract from URL
                link_elem = card.select_one(self.selectors["url"])
                if link_elem and link_elem.get("href"):
                    url_parts = link_elem["href"].split("/")
                    external_id = url_parts[-1].replace(".htm", "") if url_parts else None

            if not external_id:
                self.logger.warning("idealista_missing_id", card_html=str(card)[:200])
                return None

            # Title
            title_elem = card.select_one(self.selectors["title"])
            title = title_elem.get_text(strip=True) if title_elem else "N/A"

            # Price
            price_elem = card.select_one(self.selectors["price"])
            price_str = price_elem.get_text(strip=True) if price_elem else "0"
            price = self._parse_price(price_str)

            if price == 0:
                self.logger.warning("idealista_invalid_price", external_id=external_id, price_str=price_str)
                return None

            # Details (size, bedrooms, bathrooms)
            details_elem = card.select_one(self.selectors["details"])
            size = None
            bedrooms = None
            bathrooms = None

            if details_elem:
                details_text = details_elem.get_text(strip=True)
                # Example: "70 m² · 2 habs. · 1 baño · 3.ª planta"

                # Extract size
                if "m²" in details_text or "m2" in details_text:
                    size = self._parse_size(details_text)

                # Extract bedrooms (habs.)
                if "hab" in details_text.lower():
                    try:
                        parts = details_text.split("·")
                        for part in parts:
                            if "hab" in part.lower():
                                bedrooms = int(''.join(filter(str.isdigit, part)))
                                break
                    except (ValueError, IndexError):
                        pass

                # Extract bathrooms (baño/baños)
                if "baño" in details_text.lower():
                    try:
                        parts = details_text.split("·")
                        for part in parts:
                            if "baño" in part.lower():
                                bathrooms = int(''.join(filter(str.isdigit, part)))
                                break
                    except (ValueError, IndexError):
                        pass

                # Extract floor
                floor = None
                if "planta" in details_text.lower():
                    try:
                        parts = details_text.split("·")
                        for part in parts:
                            if "planta" in part.lower():
                                floor_text = ''.join(filter(str.isdigit, part))
                                if floor_text:
                                    floor = int(floor_text)
                                elif "bajo" in part.lower() or "baja" in part.lower():
                                    floor = 0
                                break
                    except (ValueError, IndexError):
                        pass

            # URL
            url_elem = card.select_one(self.selectors["url"])
            listing_url = self.BASE_URL + url_elem["href"] if url_elem and url_elem.get("href") else None

            # Photo
            photo_elem = card.select_one(self.selectors["photo"])
            main_photo_url = photo_elem.get("src") or photo_elem.get("data-src") if photo_elem else None

            # Features (elevator, AC, etc.)
            features = []
            features_elem = card.select(self.selectors.get("features", ".item-tags span"))
            for feat in features_elem:
                feat_text = feat.get_text(strip=True).lower()
                if feat_text:
                    features.append(feat_text)

            # Neighborhood (extract from title or details)
            neighborhood = None
            if "," in title:
                # Title format: "Piso en Calle Aragón, Eixample"
                parts = title.split(",")
                if len(parts) >= 2:
                    neighborhood = parts[-1].strip()

            # Address (extract from title)
            address = None
            if "en " in title.lower():
                try:
                    address = title.split("en ", 1)[1].split(",")[0].strip()
                except IndexError:
                    pass

            # Create Listing object
            listing = Listing(
                external_id=f"{self.SOURCE_NAME}_{external_id}",
                source=self.SOURCE_NAME,
                title=title,
                description="",  # Will need to scrape detail page for full description
                url=listing_url,
                price=float(price),
                size=float(size) if size else None,
                bedrooms=bedrooms,
                bathrooms=bathrooms,
                floor=floor if 'floor' in locals() else None,
                neighborhood=neighborhood,
                city="Barcelona",
                address=address,
                main_photo_url=main_photo_url,
                photo_urls=[main_photo_url] if main_photo_url else [],
                features=features,
                is_active=True,
            )

            self.logger.debug(
                "idealista_listing_parsed",
                external_id=external_id,
                price=price,
                size=size,
                neighborhood=neighborhood,
            )

            return listing

        except Exception as e:
            self.logger.error("idealista_parse_error", error=str(e), card_html=str(card)[:200])
            raise ParsingError(f"Failed to parse Idealista listing: {e}") from e

    async def scrape(self, max_pages: int = 3) -> list[Listing]:
        """
        Scrape Idealista listings.

        Args:
            max_pages: Maximum number of pages to scrape

        Returns:
            List of Listing objects
        """
        all_listings = []

        for page in range(1, max_pages + 1):
            try:
                # Build URL
                url = self._build_search_url(page)

                # Polite delay
                await self._polite_delay()

                # Fetch page
                response = self._fetch_url(url)

                # Parse HTML
                soup = self._parse_html(response.text)

                # Find all listing cards
                cards = soup.select(self.selectors["listing_container"])

                self.logger.info(
                    "idealista_page_scraped",
                    page=page,
                    cards_found=len(cards),
                )

                if not cards:
                    self.logger.warning("idealista_no_cards_found", page=page, url=url)
                    break  # No more results

                # Parse each card
                for card in cards:
                    listing = self._parse_listing_card(card)
                    if listing:
                        all_listings.append(listing)

            except Exception as e:
                self.logger.error("idealista_page_error", page=page, error=str(e))
                # Continue to next page even if this one fails
                continue

        self.logger.info(
            "idealista_scrape_complete",
            pages_scraped=max_pages,
            listings_found=len(all_listings),
        )

        return all_listings
