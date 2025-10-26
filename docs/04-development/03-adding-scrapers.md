# Adding New Scrapers

Step-by-step guide to extend Lugar to scrape new apartment listing sources.

## Overview

Lugar's scraper system is designed to be **easily extensible**. Adding a new listing source typically takes 1-2 hours and requires:

1. Create scraper class extending `BaseScraper`
2. Implement parsing logic
3. Add configuration
4. Register scraper
5. Test thoroughly

## Step 1: Create Scraper Class

Create a new file in `src/scrapers/` named after your source:

```python
# src/scrapers/ejemplo.py

from typing import List, Optional
from bs4 import BeautifulSoup
import httpx
from .base import BaseScraper
from ..database import Listing
from ..config import settings

class EjemploScraper(BaseScraper):
    """Scraper for ejemplo.com apartment listings"""

    SOURCE_NAME = "ejemplo"
    BASE_URL = "https://www.ejemplo.com"

    def __init__(self):
        super().__init__()
        self.client = httpx.AsyncClient(
            headers=self._get_headers(),
            timeout=30.0,
            follow_redirects=True
        )

    def _get_headers(self) -> dict:
        """Return headers to appear like a real browser"""
        return {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ...',
            'Accept': 'text/html,application/xhtml+xml,application/xml',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }

    async def scrape(self) -> List[Listing]:
        """Main scraping entry point"""
        listings = []

        # Build search URL from preferences
        search_url = self._build_search_url()

        # Fetch search results (handle pagination if needed)
        page = 1
        max_pages = 5

        while page <= max_pages:
            url = f"{search_url}&page={page}"
            html = await self._fetch_page(url)

            if not html:
                break

            # Parse listings from search results page
            page_listings = await self._parse_search_results(html)
            listings.extend(page_listings)

            # Check if there are more pages
            if not self._has_next_page(html):
                break

            page += 1
            await self._rate_limit_delay()

        self.logger.info(f"Scraped {len(listings)} listings from {self.SOURCE_NAME}")
        return listings

    def _build_search_url(self) -> str:
        """Construct search URL from user preferences"""
        prefs = self.preferences

        # Example URL construction
        # https://ejemplo.com/alquiler/barcelona?min_price=800&max_price=1500
        params = {
            'min_price': prefs['price']['min'],
            'max_price': prefs['price']['max'],
            'min_size': prefs['size']['min'],
            'bedrooms': prefs.get('bedrooms', {}).get('min', 1),
        }

        # Add neighborhoods if specified
        if prefs.get('neighborhoods'):
            params['neighborhoods'] = ','.join(prefs['neighborhoods'])

        query_string = '&'.join(f"{k}={v}" for k, v in params.items())
        return f"{self.BASE_URL}/alquiler/barcelona?{query_string}"

    async def _fetch_page(self, url: str) -> Optional[str]:
        """Fetch HTML content from URL"""
        try:
            response = await self.client.get(url)
            response.raise_for_status()
            return response.text
        except Exception as e:
            self.logger.error(f"Failed to fetch {url}: {e}")
            return None

    async def _parse_search_results(self, html: str) -> List[Listing]:
        """Parse search results page to extract listings"""
        soup = BeautifulSoup(html, 'html.parser')
        listings = []

        # Find all listing cards (adjust selector for your site)
        listing_cards = soup.select('.listing-card')  # Example selector

        for card in listing_cards:
            try:
                listing = await self._parse_listing_card(card)
                if listing:
                    listings.append(listing)
            except Exception as e:
                self.logger.warning(f"Failed to parse listing card: {e}")
                continue

        return listings

    async def _parse_listing_card(self, card) -> Optional[Listing]:
        """Parse individual listing card from search results"""
        try:
            # Extract data (adjust selectors for your site)
            external_id = card.get('data-id')  # or extract from URL
            title = card.select_one('.listing-title').text.strip()
            price_text = card.select_one('.listing-price').text.strip()
            price = self._parse_price(price_text)
            url = card.select_one('a')['href']

            # Make URL absolute if needed
            if url.startswith('/'):
                url = f"{self.BASE_URL}{url}"

            # Extract other fields
            size = self._parse_size(card.select_one('.listing-size').text)
            bedrooms = self._parse_number(card.select_one('.bedrooms').text)
            neighborhood = card.select_one('.neighborhood').text.strip()

            # Some sites show limited info in search results,
            # may need to fetch detail page for full data
            # full_listing = await self._fetch_listing_details(url)

            return Listing(
                external_id=external_id,
                source=self.SOURCE_NAME,
                url=url,
                title=title,
                price=price,
                size=size,
                bedrooms=bedrooms,
                neighborhood=neighborhood,
                first_seen=datetime.utcnow()
            )

        except Exception as e:
            self.logger.warning(f"Failed to parse listing card: {e}")
            return None

    def _parse_price(self, price_text: str) -> int:
        """Extract numeric price from text like '1.200 €/mes'"""
        # Remove everything except digits
        digits = ''.join(c for c in price_text if c.isdigit())
        return int(digits) if digits else 0

    def _parse_size(self, size_text: str) -> int:
        """Extract numeric size from text like '75 m²'"""
        digits = ''.join(c for c in size_text if c.isdigit())
        return int(digits) if digits else 0

    def _parse_number(self, text: str) -> int:
        """Extract first number from text"""
        import re
        match = re.search(r'\d+', text)
        return int(match.group()) if match else 0

    def _has_next_page(self, html: str) -> bool:
        """Check if there's a next page of results"""
        soup = BeautifulSoup(html, 'html.parser')
        next_button = soup.select_one('.pagination .next')
        return next_button is not None and not next_button.has_attr('disabled')

    async def _rate_limit_delay(self):
        """Respectful rate limiting between requests"""
        import asyncio
        await asyncio.sleep(2)  # 2 second delay between pages

    async def close(self):
        """Clean up resources"""
        await self.client.aclose()
```

## Step 2: Implement BaseScraper Interface

Every scraper must implement the `BaseScraper` abstract class:

```python
# src/scrapers/base.py (reference)

from abc import ABC, abstractmethod
from typing import List
from ..database import Listing
import logging

class BaseScraper(ABC):
    """Abstract base class for all scrapers"""

    SOURCE_NAME: str  # Override in subclass

    def __init__(self):
        self.logger = logging.getLogger(f"scraper.{self.SOURCE_NAME}")
        self.preferences = self._load_preferences()

    @abstractmethod
    async def scrape(self) -> List[Listing]:
        """
        Scrape listings from source.
        Returns list of Listing objects.
        """
        pass

    def _load_preferences(self) -> dict:
        """Load search criteria from config"""
        import json
        with open('config/preferences.json') as f:
            return json.load(f)['criteria']
```

## Step 3: Add Scraper Configuration

Add your scraper to `config/scrapers.json`:

```json
{
  "sources": [
    {
      "name": "ejemplo",
      "enabled": true,
      "priority": 3,
      "description": "Ejemplo.com apartment listings",
      "config": {
        "base_url": "https://www.ejemplo.com",
        "search_path": "/alquiler/barcelona",
        "max_pages": 5,
        "rate_limit_seconds": 2,
        "requires_javascript": false,
        "notes": "Simple HTML scraping, no anti-bot measures"
      },
      "selectors": {
        "listing_card": ".listing-card",
        "title": ".listing-title",
        "price": ".listing-price",
        "size": ".listing-size",
        "bedrooms": ".bedrooms",
        "bathrooms": ".bathrooms",
        "neighborhood": ".neighborhood",
        "url": "a",
        "photo": "img.listing-photo",
        "next_page": ".pagination .next"
      }
    }
  ]
}
```

## Step 4: Register Scraper

Add to `src/scrapers/manager.py`:

```python
# src/scrapers/manager.py

from .idealista import IdealistaScraper
from .fotocasa import FotocasaScraper
from .ejemplo import EjemploScraper  # Add import

class ScraperManager:
    """Manages all scrapers"""

    SCRAPERS = {
        'idealista': IdealistaScraper,
        'fotocasa': FotocasaScraper,
        'ejemplo': EjemploScraper,  # Register here
    }

    def get_enabled_scrapers(self) -> List[BaseScraper]:
        """Return list of enabled scraper instances"""
        scrapers = []
        config = self._load_scraper_config()

        for source in config['sources']:
            if source['enabled']:
                scraper_class = self.SCRAPERS.get(source['name'])
                if scraper_class:
                    scrapers.append(scraper_class())

        return scrapers
```

## Step 5: Write Tests

Create tests in `tests/test_scrapers.py`:

```python
# tests/test_scrapers.py

import pytest
from src.scrapers.ejemplo import EjemploScraper

@pytest.mark.asyncio
async def test_ejemplo_scraper_initialization():
    """Test scraper can be initialized"""
    scraper = EjemploScraper()
    assert scraper.SOURCE_NAME == "ejemplo"
    assert scraper.BASE_URL == "https://www.ejemplo.com"

@pytest.mark.asyncio
async def test_ejemplo_scraper_parse_price():
    """Test price parsing"""
    scraper = EjemploScraper()
    assert scraper._parse_price("1.200 €/mes") == 1200
    assert scraper._parse_price("850€") == 850

@pytest.mark.asyncio
async def test_ejemplo_scraper_parse_size():
    """Test size parsing"""
    scraper = EjemploScraper()
    assert scraper._parse_size("75 m²") == 75
    assert scraper._parse_size("120m2") == 120

@pytest.mark.asyncio
async def test_ejemplo_scraper_build_url():
    """Test URL construction from preferences"""
    scraper = EjemploScraper()
    url = scraper._build_search_url()
    assert "min_price=800" in url
    assert "max_price=1400" in url
    assert "/barcelona" in url

@pytest.mark.asyncio
async def test_ejemplo_scraper_full_scrape():
    """Integration test: actually scrape (use sparingly)"""
    scraper = EjemploScraper()
    listings = await scraper.scrape()

    assert isinstance(listings, list)
    if listings:  # If any found
        listing = listings[0]
        assert listing.source == "ejemplo"
        assert listing.price > 0
        assert listing.url.startswith("http")

    await scraper.close()
```

## Advanced Techniques

### Handling JavaScript-Rendered Sites

Some sites require JavaScript to load content. Use Playwright:

```python
from playwright.async_api import async_playwright

class JavaScriptScraper(BaseScraper):
    async def scrape(self) -> List[Listing]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            await page.goto(self._build_search_url())
            await page.wait_for_selector('.listing-card')  # Wait for content

            html = await page.content()
            listings = await self._parse_search_results(html)

            await browser.close()
            return listings
```

Add `playwright` to `requirements.txt`:

```txt
playwright==1.40.0
```

### Handling Pagination

**Load More Button:**

```python
while True:
    # Parse current page
    listings.extend(await self._parse_search_results(html))

    # Check for "Load More" button
    load_more = soup.select_one('button.load-more')
    if not load_more or load_more.get('disabled'):
        break

    # Click and wait for new content
    await page.click('button.load-more')
    await page.wait_for_timeout(2000)
    html = await page.content()
```

**Infinite Scroll:**

```python
previous_height = 0
while True:
    # Scroll to bottom
    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    await page.wait_for_timeout(2000)

    # Check if new content loaded
    current_height = await page.evaluate("document.body.scrollHeight")
    if current_height == previous_height:
        break  # No more content
    previous_height = current_height
```

### Handling Anti-Bot Measures

**Rotating User Agents:**

```python
import random

USER_AGENTS = [
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ...',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...',
    'Mozilla/5.0 (X11; Linux x86_64) ...',
]

def _get_headers(self) -> dict:
    return {
        'User-Agent': random.choice(USER_AGENTS),
        # ... other headers
    }
```

**Request Delays:**

```python
import random
import asyncio

async def _rate_limit_delay(self):
    # Random delay between 2-5 seconds
    delay = random.uniform(2.0, 5.0)
    await asyncio.sleep(delay)
```

**Proxies (if needed):**

```python
self.client = httpx.AsyncClient(
    proxies={
        "http://": "http://proxy.example.com:8080",
        "https://": "http://proxy.example.com:8080",
    }
)
```

### Caching HTML for Development

Save HTML responses to avoid repeated requests during development:

```python
import hashlib
from pathlib import Path

async def _fetch_page(self, url: str) -> Optional[str]:
    # Generate cache filename from URL
    cache_key = hashlib.md5(url.encode()).hexdigest()
    cache_file = Path(f"scraped_data/{self.SOURCE_NAME}_{cache_key}.html")

    # Check cache first
    if cache_file.exists():
        self.logger.debug(f"Loading from cache: {url}")
        return cache_file.read_text()

    # Fetch fresh
    response = await self.client.get(url)
    html = response.text

    # Save to cache
    cache_file.parent.mkdir(exist_ok=True)
    cache_file.write_text(html)

    return html
```

## Common Pitfalls

### 1. Hardcoded Selectors

**Problem:** Selectors change when site updates
**Solution:** Store selectors in `config/scrapers.json`

### 2. Missing Error Handling

**Problem:** One bad listing crashes entire scrape
**Solution:** Try/except around each listing parse

### 3. No Rate Limiting

**Problem:** Get IP banned
**Solution:** Always add delays between requests

### 4. Assuming Data Exists

**Problem:** `KeyError` when field missing
**Solution:** Use `.get()` and provide defaults

### 5. Not Handling Pagination

**Problem:** Only get first page
**Solution:** Implement pagination logic

## Checklist

Before submitting your scraper:

- [ ] Extends `BaseScraper`
- [ ] Implements `async def scrape() -> List[Listing]`
- [ ] Respects rate limiting (2+ second delays)
- [ ] Handles missing fields gracefully
- [ ] Includes error logging
- [ ] Added to `config/scrapers.json`
- [ ] Registered in `ScraperManager.SCRAPERS`
- [ ] Has unit tests for parsing logic
- [ ] Has integration test that actually scrapes
- [ ] Documentation string explaining source
- [ ] Tested locally and returns valid `Listing` objects

## Testing Your Scraper

```bash
# Run just your scraper's tests
pytest tests/test_scrapers.py::test_ejemplo_scraper_full_scrape -v

# Test actual scraping (integration test)
python -c "
import asyncio
from src.scrapers.ejemplo import EjemploScraper

async def test():
    scraper = EjemploScraper()
    listings = await scraper.scrape()
    print(f'Found {len(listings)} listings')
    if listings:
        print(listings[0])
    await scraper.close()

asyncio.run(test())
"
```

## Resources

- [BeautifulSoup Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [httpx Documentation](https://www.python-httpx.org/)
- [Playwright for Python](https://playwright.dev/python/)
- [CSS Selectors Reference](https://www.w3schools.com/cssref/css_selectors.php)

## Next Steps

- [Testing Guide](./04-testing.md)
- [Code Standards](./05-code-standards.md)
- [Project Structure](./02-project-structure.md)
