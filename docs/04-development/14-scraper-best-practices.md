# Scraper Best Practices

**Last Updated**: 2025-10-26

---

## Architecture

### Use BaseScraper

```python
from src.scrapers.base import BaseScraper
from src.database import Listing

class MyS

craper(BaseScraper):
    SOURCE_NAME = "example"
    BASE_URL = "https://example.com"

    async def scrape(self) -> list[Listing]:
        # Implement scraping logic
        pass

    def _build_search_url(self, page: int = 1) -> str:
        # Build URL from preferences
        pass

    def _parse_listing_card(self, card) -> Listing | None:
        # Parse listing card
        pass
```

---

## HTTP Requests

### Always Use curl-cffi

```python
# ❌ Bad
import requests
response = requests.get(url)

# ✅ Good
response = self._fetch_url(url)  # Uses curl-cffi internally
```

### Add Polite Delays

```python
for page in range(1, max_pages + 1):
    await self._polite_delay()  # Built-in delay
    response = self._fetch_url(build_url(page))
```

---

## Error Handling

### Catch Specific Exceptions

```python
from src.scrapers.base import AntiBotDetected, ParsingError

try:
    response = self._fetch_url(url)
except AntiBotDetected:
    self.logger.warning("blocked", source=self.SOURCE_NAME)
    return []
except ParsingError as e:
    self.logger.error("parse_failed", error=str(e))
    return []
```

### Log All Events

```python
from src.logging_config import log_scraping_event

log_scraping_event(self.logger, "started", source=self.SOURCE_NAME, pages=max_pages)

# ... scraping logic

log_scraping_event(self.logger, "completed", source=self.SOURCE_NAME,
    listings_found=len(listings), duration=elapsed)
```

---

## Parsing

### Use CSS Selectors

```python
soup = self._parse_html(response.text)

# ✅ Good: Specific selector
cards = soup.select("div.listing-card")

# ❌ Bad: Too generic
cards = soup.select("div")
```

### Handle Missing Data

```python
def _parse_listing_card(self, card) -> Listing | None:
    try:
        # Required fields
        title = card.select_one("h3.title").text.strip()
        price_str = card.select_one(".price").text
        price = self._parse_price(price_str)

        if not title or not price:
            return None  # Skip invalid listings

        # Optional fields
        size = None
        size_elem = card.select_one(".size")
        if size_elem:
            size = self._parse_size(size_elem.text)

        return Listing(...)
    except Exception as e:
        self.logger.warning("parse_failed", error=str(e))
        return None
```

---

## Performance

### Use Async for Multiple Requests

```python
async def scrape(self) -> list[Listing]:
    tasks = [self.scrape_page(i) for i in range(1, 4)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    listings = []
    for result in results:
        if isinstance(result, list):
            listings.extend(result)

    return listings
```

---

## Testing

### Use VCR.py for Tests

```python
import pytest
import vcr

@pytest.mark.vcr()
def test_scraper():
    scraper = MyScr

aper()
    listings = await scraper.scrape()
    assert len(listings) > 0
```

---

## Related Documentation

- [curl-cffi Guide](12-curl-cffi-guide.md)
- [Anti-Bot Systems](13-anti-bot-systems.md)
- [Adding Scrapers](03-adding-scrapers.md)
