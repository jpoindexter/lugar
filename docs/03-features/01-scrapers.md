# Scrapers

How Lugar's web scraping system works.

## Overview

Lugar automatically monitors apartment listing sites every 30 minutes (configurable) and extracts new listings.

## Supported Sources

### Idealista (Priority 1)

**URL:** <https://www.idealista.com>

Most popular property portal in Spain with the most listings.

**What we scrape:**

- Price, size, bedrooms, bathrooms
- Neighborhood, address (if shown)
- Features list (elevator, A/C, furnished, etc.)
- Photos (URLs)
- Listing description
- Posted date

**Challenges:**

- Anti-bot measures (use respectful rate limiting)
- Some data only on detail pages
- Address sometimes hidden until contact

### Fotocasa (Priority 2)

**URL:** <https://www.fotocasa.es>

Second largest portal, often has unique listings.

**What we scrape:**

- Similar data to Idealista
- Sometimes more photos
- Different feature naming

**Challenges:**

- Lazy-loaded images
- Different HTML structure per listing type

## How Scraping Works

### 1. Build Search URL

```python
# Example Idealista search URL
https://www.idealista.com/alquiler-viviendas/barcelona-barcelona/
?ordenado-por=fecha-publicacion-desc
&precioDesde=800
&precioHasta=1400
&superficieDesde=50
&habitaciones=1,2
```

### 2. Fetch Search Results

- Respect robots.txt
- Add realistic delays (2-5 seconds between requests)
- Rotate user agents
- Follow pagination (up to 5 pages by default)

### 3. Parse Listings

Extract data from HTML using BeautifulSoup:

```python
# Example selectors
listing_cards = soup.select('.item')
title = card.select_one('.item-link').text
price = card.select_one('.item-price').text
```

### 4. Check for Duplicates

Before saving:

```python
# Check if external_id already exists in database
existing = db.query(Listing).filter(
    Listing.external_id == external_id,
    Listing.source == source
).first()

if existing:
    # Update if price or details changed
    if existing.price != new_price:
        log_price_change(existing, new_price)
        existing.price = new_price
else:
    # New listing - add to database
    db.add(new_listing)
```

### 5. Save to Database

Store in PostgreSQL for AI analysis and notification.

## Scraper Configuration

Edit `config/scrapers.json`:

```json
{
  "sources": [
    {
      "name": "idealista",
      "enabled": true,
      "priority": 1,
      "config": {
        "max_pages": 5,
        "rate_limit_seconds": 3,
        "timeout_seconds": 30
      }
    }
  ],
  "global": {
    "scrape_interval_minutes": 30,
    "user_agents": [
      "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ..."
    ]
  }
}
```

## Search Criteria

Edit `config/preferences.json`:

```json
{
  "criteria": {
    "price": {"min": 800, "max": 1400},
    "size": {"min": 50},
    "bedrooms": {"min": 1},
    "neighborhoods": ["Eixample", "Gràcia", "Sants"],
    "features": {
      "required": ["elevator"],
      "preferred": ["balcony", "A/C"]
    }
  }
}
```

## Scheduling

Scraping runs automatically via APScheduler:

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()
scheduler.add_job(
    scrape_all_sources,
    'interval',
    minutes=settings.scrape_interval_minutes
)
scheduler.start()
```

## Error Handling

Scrapers handle common failures gracefully:

**Timeouts:**

```python
try:
    response = await client.get(url, timeout=30.0)
except httpx.TimeoutException:
    logger.warning(f"Timeout fetching {url}, will retry next run")
    return []
```

**Missing Data:**

```python
# Don't crash if optional field missing
bathrooms = card.select_one('.bathrooms')
listing.bathrooms = int(bathrooms.text) if bathrooms else None
```

**Rate Limiting:**

```python
if response.status_code == 429:
    logger.warning("Rate limited, backing off")
    await asyncio.sleep(60)  # Wait 1 minute
```

## Monitoring

View scraping activity:

```bash
# Check logs
tail -f logs/scrapers.log

# Database query
SELECT source, COUNT(*) as count, MAX(scraped_at) as last_scrape
FROM listings
GROUP BY source;
```

## Performance

Current performance (typical):

- **Idealista:** ~40 listings in 15 seconds
- **Fotocasa:** ~30 listings in 12 seconds
- **Total:** ~70 listings per run

Optimization strategies:

- Concurrent scraping of multiple sources
- Page fetch parallelization
- Aggressive caching during development

## Adding New Sources

See: [Adding Scrapers Guide](../04-development/03-adding-scrapers.md)

## Troubleshooting

### No listings found

1. Check search URL manually in browser
2. Verify selectors haven't changed (view scraped HTML in `scraped_data/`)
3. Check for anti-bot blocking (status code 403, CAPTCHA)

### Scraper crashing

1. Check logs for stack trace
2. Verify HTML structure hasn't changed
3. Test with cached HTML (set `use_cache=True`)

### Duplicates appearing

1. Verify `external_id` extraction is correct
2. Check deduplication logic
3. Inspect database for duplicate entries

## Resources

- [BeautifulSoup Docs](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [httpx Async Client](https://www.python-httpx.org/async/)
- [APScheduler](https://apscheduler.readthedocs.io/)

## Next Steps

- [AI Agents](./02-ai-agents.md) - How listings are filtered
- [Adding Scrapers](../04-development/03-adding-scrapers.md) - Extend to new sources
