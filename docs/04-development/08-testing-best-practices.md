# Testing Best Practices

Advanced testing patterns, anti-bot workarounds, and production-ready testing strategies for Lugar.

## Overview

This guide covers:

- **Anti-bot protection workarounds** for fixture creation
- **VCR.py cassette security** (filtering sensitive data)
- **When to use respx vs VCR.py vs fixtures**
- **Deterministic test design** (no flaky tests)
- **Test data management** (factories, faker)
- **CI/CD testing strategies**
- **Test performance optimization**

---

## Anti-Bot Protection Workarounds

### The Problem

Idealista and Fotocasa use enterprise-grade anti-bot protection:

- **Idealista**: DataDome ML-based anti-bot
  - Analyzes browser fingerprints, TLS signatures, behavior patterns
  - Returns 403 Forbidden for automated requests
  - Even Playwright in headless mode is detected

- **Fotocasa**: Geetest CAPTCHA
  - CAPTCHA challenges on suspicious requests
  - Blocks automated scraping attempts

### Solution: Fixture Creation Workflow

**DO NOT** use Playwright for production scraping. **DO** use it for one-time fixture creation:

#### Step 1: Manual Fixture Extraction (Recommended)

```bash
# 1. Open browser DevTools (Chrome/Firefox)
# 2. Navigate to target site (e.g., Idealista search results)
# 3. Right-click on listing card → Inspect
# 4. In Elements tab, right-click on <article> → Copy → Copy outerHTML
# 5. Save to tests/fixtures/idealista/listing_card_basic.html
```

**Advantages**:
- No anti-bot detection
- Can interact with site normally (scroll, click, etc.)
- Full HTML structure captured
- Can capture multiple scenarios (premium listings, missing data, etc.)

#### Step 2: Playwright for One-Time Recording (If Needed)

Only use for initial VCR.py cassette creation:

```python
# scripts/create_test_fixture.py

from playwright.async_api import async_playwright
import asyncio


async def create_fixture():
    """
    One-time script to create test fixture from real website.

    WARNING: May be blocked by anti-bot. Use browser DevTools instead.
    """
    async with async_playwright() as p:
        # Launch in headed mode (less likely to be blocked)
        browser = await p.chromium.launch(headless=False)

        # Create context with realistic settings
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080"},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            locale="es-ES",
        )

        page = await context.new_page()

        # Navigate
        await page.goto("https://www.idealista.com/alquiler-viviendas/barcelona/")

        # Wait for human-like delay
        await page.wait_for_timeout(3000)

        # Get HTML
        html = await page.content()

        # Save fixture
        with open("tests/fixtures/idealista/search_results.html", "w") as f:
            f.write(html)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(create_fixture())
```

**Run once**:
```bash
python scripts/create_test_fixture.py
# Manual verification required
# Then commit fixture to git
```

#### Step 3: Production Scraping Strategy

**For production**, use httpx + BeautifulSoup with:

1. **Rotating User Agents**
2. **Rate limiting** (2-5 second delays)
3. **Respectful scraping** (check robots.txt)
4. **Error handling** (gracefully handle 403/503)

```python
# src/scrapers/base.py

import httpx
from fake_useragent import UserAgent


class BaseScraper:
    async def _fetch(self, url: str) -> str:
        """Fetch URL with anti-bot evasion."""
        ua = UserAgent()

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    url,
                    headers={
                        "User-Agent": ua.random,
                        "Accept-Language": "es-ES,es;q=0.9",
                        "Accept": "text/html,application/xhtml+xml",
                    },
                    timeout=30.0
                )

                if response.status_code == 403:
                    # Log and handle gracefully
                    logger.warning(f"403 Forbidden for {url} - anti-bot detected")
                    return None

                response.raise_for_status()
                return response.text

            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error: {e}")
                return None
```

---

## VCR.py Cassette Security

### The Risk

VCR.py cassettes record **everything** in HTTP requests/responses:

- API keys in headers (`Authorization: Bearer sk_live_...`)
- Session cookies
- Personal data in responses (names, emails, phone numbers)
- Internal URLs

### Mitigation: Filtering Configuration

Already configured in `conftest.py`, but here's what each filter does:

```python
@pytest.fixture(scope="module")
def vcr_config():
    return {
        # Filter sensitive request headers
        "filter_headers": [
            "authorization",     # Bearer tokens, API keys
            "cookie",           # Session cookies
            "x-api-key",        # Custom API key headers
            "user-agent",       # Randomized, causes cassette mismatches
        ],

        # Filter sensitive query parameters
        "filter_query_parameters": [
            "api_key",
            "token",
            "apikey",
        ],

        # Filter sensitive POST data
        "filter_post_data_parameters": [
            "password",
            "secret",
            "api_key",
        ],
    }
```

### Pre-Commit Cassette Review Checklist

Before committing cassettes:

```bash
# 1. Review cassette content
cat tests/cassettes/test_idealista_scraper/test_search_results.yaml

# 2. Check for:
- [ ] No API keys (look for "Bearer", "sk_", "pk_", etc.)
- [ ] No personal data (names, emails, phone numbers)
- [ ] No internal URLs (staging servers, localhost)
- [ ] No session tokens (long random strings)

# 3. If sensitive data found:
#    - Add to filter configuration
#    - Delete cassette
#    - Re-record with filters
pytest tests/integration/ --record-mode=all
```

### Custom Response Scrubbing

For complex scrubbing (e.g., remove phone numbers from HTML):

```python
def scrub_response_data(response):
    """Custom scrubbing for VCR.py cassettes."""
    import re

    # Scrub phone numbers (Spanish format)
    body = response["body"]["string"]
    if isinstance(body, bytes):
        body = body.decode("utf-8")

    # Replace phone numbers with placeholder
    body = re.sub(r"\+34\s?\d{3}\s?\d{3}\s?\d{3}", "+34 XXX XXX XXX", body)

    # Replace emails
    body = re.sub(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", "redacted@example.com", body)

    response["body"]["string"] = body.encode("utf-8") if isinstance(response["body"]["string"], bytes) else body
    return response


# Use in vcr_config
@pytest.fixture(scope="module")
def vcr_config():
    return {
        # ... other config
        "before_record_response": scrub_response_data,
    }
```

---

## When to Use: respx vs VCR.py vs Fixtures

### Decision Matrix

| Scenario | Tool | Reason |
|----------|------|--------|
| **Unit test parsing logic** | Static Fixtures | Fast, isolated, no HTTP overhead |
| **Test edge cases** (missing price, no photos) | Static Fixtures | Hand-crafted specific scenarios |
| **Integration test with real HTML** | VCR.py | Deterministic, real-world data |
| **Test HTTP error handling** (404, 500) | respx | Easy to mock error responses |
| **Test rate limiting logic** | respx | Control timing, delays |
| **Test full scraper workflow** | VCR.py | Real HTML structure, pagination |
| **E2E test** (scrape → DB → AI) | Docker + real services | Full system integration |

### Example: Layered Testing Approach

```python
# Layer 1: Unit test with fixture (fast)
@pytest.mark.unit
def test_parse_price_edge_cases():
    """Test price parsing with hand-crafted HTML."""
    fixture = Path("tests/fixtures/idealista/listing_card_missing_price.html").read_text()
    soup = BeautifulSoup(fixture, "html.parser")

    listing = IdealistaScraper()._parse_listing_card(soup.find("article"))
    assert listing.price is None


# Layer 2: Integration test with VCR.py (medium)
@pytest.mark.integration
@pytest.mark.vcr
@pytest.mark.asyncio
async def test_scraper_with_real_html():
    """Test scraper with real HTML from Idealista (VCR.py recorded)."""
    scraper = IdealistaScraper()
    listings = await scraper.scrape()

    assert len(listings) > 0
    assert all(listing.price > 0 for listing in listings)


# Layer 3: E2E test with Docker (slow)
@pytest.mark.e2e
@pytest.mark.requires_docker
@pytest.mark.asyncio
async def test_full_pipeline(async_db_session):
    """Test scrape → database → AI filter → notification."""
    # Full workflow test
    pass
```

---

## Deterministic Test Design

### Avoid Time-Dependent Tests

**Bad** (flaky):
```python
def test_listing_age():
    listing = create_listing()
    assert listing.created_at == datetime.now()  # FLAKY: timing issues
```

**Good** (deterministic):
```python
def test_listing_age(frozen_time):
    """Use freezegun for time-dependent tests."""
    frozen_time.freeze("2024-01-01 12:00:00")

    listing = create_listing()
    assert listing.created_at == datetime(2024, 1, 1, 12, 0, 0)
```

### Avoid Random Data in Assertions

**Bad** (non-deterministic):
```python
def test_listing_creation():
    listing = create_listing()
    # If create_listing() uses Faker, this will fail randomly
    assert listing.title == "Apartment in Barcelona"
```

**Good** (explicit):
```python
def test_listing_creation():
    listing = create_listing(title="Test Apartment")
    assert listing.title == "Test Apartment"
```

### Avoid External API Calls in Unit Tests

**Bad** (slow, flaky):
```python
@pytest.mark.unit  # Should be fast!
async def test_filter():
    agent = FilterAgent()  # Makes real Anthropic API call
    score = await agent.score_listing(listing, criteria)
    assert score > 70
```

**Good** (mocked):
```python
@pytest.mark.unit
async def test_filter(mock_ai_client):
    """Mock AI client to avoid real API calls."""
    agent = FilterAgent(client=mock_ai_client)
    score = await agent.score_listing(listing, criteria)
    assert score == 75  # Deterministic mock response
```

---

## Test Data Management

### Factory Pattern

Use `factory_boy` for complex test data:

```python
# tests/factories.py

import factory
from factory import Faker
from src.database import Listing


class ListingFactory(factory.Factory):
    """Factory for creating test listings."""
    class Meta:
        model = Listing

    external_id = factory.Sequence(lambda n: f"test_{n}")
    source = "idealista"
    url = factory.LazyAttribute(lambda obj: f"https://idealista.com/{obj.external_id}")
    title = Faker("sentence", nb_words=6, locale="es_ES")
    description = Faker("paragraph", locale="es_ES")
    price = Faker("random_int", min=800, max=2000)
    size = Faker("random_int", min=40, max=120)
    bedrooms = Faker("random_int", min=1, max=4)
    bathrooms = Faker("random_int", min=1, max=2)
    neighborhood = Faker("random_element", elements=("Eixample", "Gràcia", "Sants", "Born"))


# Usage in tests
@pytest.mark.unit
def test_with_factory():
    # Create with defaults
    listing = ListingFactory()
    assert listing.price >= 800

    # Create with overrides
    listing = ListingFactory(price=1200, bedrooms=2)
    assert listing.price == 1200

    # Create batch
    listings = ListingFactory.create_batch(10)
    assert len(listings) == 10
```

### Faker for Realistic Data

```python
from faker import Faker

fake = Faker(locale="es_ES")  # Spanish locale

def test_with_faker():
    # Generate Spanish addresses
    address = fake.address()

    # Generate Spanish names
    name = fake.name()

    # Generate realistic dates
    date = fake.date_between(start_date="-30d", end_date="today")
```

---

## CI/CD Testing Strategies

### GitHub Actions Workflow

```yaml
# .github/workflows/ci.yml

name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  # Fast unit tests (run on every commit)
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run unit tests
        run: pytest -m unit --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3

  # Integration tests (run on PR)
  integration-tests:
    runs-on: ubuntu-latest
    if: github.event_name == 'pull_request'

    services:
      postgres:
        image: postgres:14-alpine
        env:
          POSTGRES_PASSWORD: password
          POSTGRES_DB: lugar_test

    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run integration tests
        run: pytest -m integration -v
        env:
          DATABASE_URL: postgresql://postgres:password@localhost:5432/lugar_test

  # E2E tests (run on main branch only)
  e2e-tests:
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'

    steps:
      - uses: actions/checkout@v3

      - name: Run E2E tests with Docker Compose
        run: docker-compose --profile test up --abort-on-container-exit
```

### Pre-commit Hook Integration

Already configured, but here's the strategy:

```yaml
# .pre-commit-config.yaml (excerpt)

# Fast checks on every commit (<2s)
- repo: local
  hooks:
    - id: pytest-unit
      name: Fast unit tests
      entry: pytest -m unit --tb=short -q
      language: system
      pass_filenames: false
      stages: [commit]

# Slower checks on pre-push
- repo: local
  hooks:
    - id: pytest-integration
      name: Integration tests
      entry: pytest -m integration --tb=short
      language: system
      pass_filenames: false
      stages: [push]
```

---

## Test Performance Optimization

### Parallel Test Execution

```bash
# Install pytest-xdist
pip install pytest-xdist

# Run tests in parallel
pytest -n auto  # Auto-detect CPU cores
pytest -n 4     # Use 4 workers

# Good for large test suites
pytest tests/ -n 8 --dist loadscope
```

### Test Profiling

Find slow tests:

```bash
# Show 10 slowest tests
pytest --durations=10

# Show all test durations
pytest --durations=0
```

### Caching with pytest-cache

```bash
# Run only failed tests from last run
pytest --lf

# Run failed first, then others
pytest --ff

# Cache results
pytest --cache-clear  # Clear cache
```

### Database Optimization for Tests

```python
# Use transactions for fast rollback
@pytest.fixture
async def async_db_session():
    """Fast database session with transaction rollback."""
    async with engine.begin() as conn:
        async with AsyncSession(conn) as session:
            yield session
            # Automatic rollback on fixture cleanup
```

---

## Common Pitfalls

### 1. Not Mocking External Services

**Problem**: Tests fail when API is down or rate-limited.

**Solution**: Always mock external services in unit tests.

### 2. Hardcoded Timestamps

**Problem**: Tests fail in different timezones.

**Solution**: Use `freezegun` or explicit UTC timestamps.

### 3. Test Pollution

**Problem**: One test modifies global state, affecting others.

**Solution**: Use database transactions, reset mocks, isolate fixtures.

### 4. Over-Mocking

**Problem**: Tests pass but production code fails.

**Solution**: Balance unit tests (mocked) with integration tests (real services).

### 5. Ignoring Cassette Updates

**Problem**: VCR.py cassettes become outdated when website changes.

**Solution**: Regularly re-record cassettes (monthly):
```bash
pytest tests/integration/ --record-mode=all
```

---

## Advanced Patterns

### Parametrized Tests

```python
@pytest.mark.parametrize("price_str,expected", [
    ("1.200 €/mes", 1200),
    ("850€", 850),
    ("1,500 EUR", 1500),
    ("Precio a consultar", None),
])
def test_price_parsing_variants(price_str, expected):
    """Test price parsing with multiple input formats."""
    assert parse_price(price_str) == expected
```

### Async Fixtures

```python
@pytest_asyncio.fixture
async def sample_listings():
    """Async fixture that creates test data."""
    async with async_db_session() as session:
        listings = [
            ListingFactory() for _ in range(10)
        ]
        for listing in listings:
            session.add(listing)
        await session.commit()
        return listings
```

### Conditional Test Skipping

```python
@pytest.mark.skipif(not os.getenv("REAL_API_KEY"), reason="No API key")
async def test_with_real_api():
    """Only run if real API key available."""
    pass


@pytest.mark.skip(reason="Temporarily disabled due to site changes")
def test_fotocasa():
    pass
```

---

## Next Steps

- [Testing Guide](./04-testing.md) - Main testing documentation
- [Code Standards](./05-code-standards.md) - Style guide
- [Local Setup](./01-local-setup.md) - Development environment

---

**Resources**:
- [pytest Best Practices](https://docs.pytest.org/en/stable/goodpractices.html)
- [VCR.py Security](https://vcrpy.readthedocs.io/en/latest/advanced.html#filter-sensitive-data)
- [Factory Boy Documentation](https://factoryboy.readthedocs.io/)
- [Faker Documentation](https://faker.readthedocs.io/)
