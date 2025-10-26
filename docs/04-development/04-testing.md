# Testing Strategy

Comprehensive testing infrastructure for Lugar using a 3-layer approach: Unit → Integration → E2E.

## Overview

Lugar uses a modern, layered testing strategy designed for:

- **Speed**: Fast unit tests run on every commit (<2s)
- **Reliability**: Deterministic tests using VCR.py HTTP recording
- **Isolation**: Docker-based integration tests
- **Realism**: E2E tests with real services (PostgreSQL, Telegram mocks)

### 3-Layer Testing Strategy

```
┌─────────────────────────────────────────────────────────────┐
│ Layer 1: Unit Tests (Fast, Isolated)                       │
│ • respx mocking for httpx requests                         │
│ • Minimal HTML fixtures                                     │
│ • Run on every commit (~2s)                                 │
│ • Test: parsing, validation, business logic                 │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Layer 2: Integration Tests (Medium, Recorded)              │
│ • VCR.py cassettes (record/replay HTTP)                    │
│ • Real HTML from target websites                           │
│ • Run on pre-push (~5-10s)                                  │
│ • Test: full scraper workflow, API integration              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Layer 3: E2E Tests (Slow, Real Services)                   │
│ • Docker Compose test profile                              │
│ • Real PostgreSQL (in-memory)                              │
│ • Run manually before deployment (~30-60s)                  │
│ • Test: scrape → DB → AI filter → Telegram notification    │
└─────────────────────────────────────────────────────────────┘
```

### Anti-Bot Protection Discovery

**Critical**: Real apartment listing sites have enterprise-grade anti-bot protection:

- **Idealista**: DataDome ML-based anti-bot (returns 403 Forbidden)
- **Fotocasa**: Geetest CAPTCHA protection

**Recommendation**: Use httpx + BeautifulSoup for production scraping. Use Playwright **only** for one-time fixture creation via browser DevTools.

---

## Test Framework

We use **pytest** with extensive async support and modern mocking tools.

### Testing Dependencies

```bash
# Core testing framework
pytest==7.4.4              # Main test framework
pytest-asyncio==0.23.4     # Async support (required for httpx, Telegram bot)
pytest-cov==4.1.0          # Coverage reporting
pytest-mock==3.12.0        # Mocking utilities
pytest-timeout==2.2.0      # Test timeouts

# HTTP Mocking & Recording
vcrpy==6.0.2               # Record/replay HTTP interactions
pytest-recording==0.13.2   # pytest integration for VCR.py
respx==0.21.1              # httpx-specific async mocking

# Infrastructure Testing
pytest-docker==2.0.0       # Docker fixtures for integration tests
freezegun==1.4.0           # Time mocking for APScheduler tests

# Test Data Generation
factory-boy==3.3.0         # Test data factories
faker==22.0.0              # Fake data generation
```

### Installation

```bash
# All testing dependencies already in requirements.txt
pip install -r requirements.txt

# Verify pytest installed
pytest --version
```

---

## Test Structure

```
tests/
├── conftest.py              # Shared fixtures (180+ lines)
│
├── unit/                    # Fast unit tests (respx mocking)
│   ├── __init__.py
│   ├── test_scrapers.py     # Scraper parsing logic
│   ├── test_ai.py           # AI filter logic
│   └── test_telegram.py     # Telegram command handlers
│
├── integration/             # Integration tests (VCR.py cassettes)
│   ├── __init__.py
│   ├── test_scraper_integration.py  # Full scraper workflow
│   └── test_database.py     # Database operations
│
├── e2e/                     # End-to-end workflow tests
│   ├── __init__.py
│   └── test_full_pipeline.py  # Scrape → DB → AI → Telegram
│
├── cassettes/               # VCR.py HTTP recordings
│   ├── README.md            # Security & usage guide
│   ├── test_idealista_scraper/
│   │   ├── test_search_results.yaml
│   │   └── test_listing_details.yaml
│   └── test_fotocasa_scraper/
│       └── test_search_results.yaml
│
└── fixtures/                # Static HTML/JSON test data
    ├── README.md            # Fixture creation guide
    ├── idealista/
    │   ├── listing_card_basic.html
    │   ├── listing_card_missing_price.html
    │   └── empty_results.html
    └── fotocasa/
        └── listing_card.html
```

### Test Markers

Pytest markers for granular test selection:

```python
# Run specific test categories
pytest -m unit              # Fast unit tests only
pytest -m integration       # Integration tests with VCR.py
pytest -m e2e               # End-to-end tests
pytest -m slow              # Slow tests (skip in CI)
pytest -m "not slow"        # Skip slow tests
pytest -m scraper           # All scraper tests
pytest -m ai                # All AI component tests
pytest -m telegram          # All Telegram bot tests

# Special markers
pytest -m manual            # Tests requiring manual VCR.py recording
pytest -m requires_api      # Tests needing real AI API calls
pytest -m requires_docker   # Tests needing Docker services
pytest -m smoke             # Fast, critical path smoke tests
```

---

## Layer 1: Unit Tests (Fast, Isolated)

### respx HTTP Mocking

For testing scrapers without real HTTP calls:

```python
# tests/unit/test_scrapers.py

import pytest
from httpx import Response
from src.scrapers.idealista import IdealistaScraper


@pytest.mark.unit
@pytest.mark.asyncio
async def test_scraper_price_parsing(mock_httpx_client):
    """Test price extraction using respx mocking."""
    # Arrange: Mock HTTP response
    mock_httpx_client.get("https://www.idealista.com/alquiler-viviendas/barcelona/").mock(
        return_value=Response(
            200,
            text="""
            <article class="item">
                <span class="item-price">1.200 €/mes</span>
                <span class="item-detail">75 m² · 2 hab.</span>
            </article>
            """
        )
    )

    # Act: Run scraper
    scraper = IdealistaScraper()
    listings = await scraper.scrape()

    # Assert: Verify parsing
    assert len(listings) > 0
    assert listings[0].price == 1200
    assert listings[0].size == 75
    assert listings[0].bedrooms == 2
```

### Fixture-Based Testing

For edge cases and specific HTML structures:

```python
from pathlib import Path
from bs4 import BeautifulSoup


@pytest.mark.unit
def test_parse_listing_missing_price():
    """Test graceful handling of missing price."""
    # Load fixture
    fixture_path = Path(__file__).parent.parent / "fixtures" / "idealista" / "listing_card_missing_price.html"
    html = fixture_path.read_text()

    # Parse
    soup = BeautifulSoup(html, "html.parser")
    scraper = IdealistaScraper()
    listing = scraper._parse_listing_card(soup.find("article"))

    # Should handle gracefully
    assert listing.price is None or listing.price == 0
```

---

## Layer 2: Integration Tests (VCR.py)

### What is VCR.py?

VCR.py **records** real HTTP interactions to YAML "cassettes" and **replays** them in tests. This makes tests:

- **Fast**: No real network calls
- **Deterministic**: Same responses every time
- **Offline**: Tests work without internet
- **Safe**: No rate limits or API costs

### Recording Cassettes

```bash
# Record new cassettes (only if they don't exist)
pytest tests/integration/ --record-mode=once

# Re-record all cassettes (updates existing)
pytest tests/integration/ --record-mode=all

# Use existing only (fail if missing)
pytest tests/integration/ --record-mode=none
```

### Integration Test Example

```python
# tests/integration/test_scraper_integration.py

import pytest


@pytest.mark.integration
@pytest.mark.vcr  # VCR.py will record/replay this test
@pytest.mark.asyncio
async def test_idealista_scraper_real_html():
    """Test scraper with real HTML from Idealista."""
    from src.scrapers.idealista import IdealistaScraper

    scraper = IdealistaScraper()
    listings = await scraper.scrape()

    # Verify real data structure
    assert len(listings) > 0
    assert all(listing.external_id for listing in listings)
    assert all(listing.source == "idealista" for listing in listings)
    assert all(listing.url.startswith("https://www.idealista.com") for listing in listings)
```

**How it works:**

1. **First run**: VCR.py makes real HTTP request, saves response to `tests/cassettes/test_idealista_scraper_real_html.yaml`
2. **Subsequent runs**: VCR.py replays saved response (no network call)

### VCR.py Configuration

See `conftest.py` for complete configuration:

```python
@pytest.fixture(scope="module")
def vcr_config():
    """VCR.py configuration with sensitive data filtering."""
    return {
        # Filter sensitive headers
        "filter_headers": ["authorization", "cookie", "x-api-key", "user-agent"],
        # Filter sensitive query params
        "filter_query_parameters": ["api_key", "token"],
        # Cassette storage
        "cassette_library_dir": "tests/cassettes",
        # Record mode
        "record_mode": "once",  # Only record if cassette doesn't exist
    }
```

**Security**: Always review cassettes before committing to ensure no sensitive data leaked. See `tests/cassettes/README.md` for details.

---

## Layer 3: E2E Tests (Docker)

### Docker Test Profile

Run full workflow tests with real PostgreSQL:

```bash
# Run all integration/E2E tests
docker-compose --profile test up --abort-on-container-exit

# Run specific E2E tests
docker-compose --profile test run test-runner pytest tests/e2e/ -v

# Run with coverage
docker-compose --profile test run test-runner pytest tests/integration/ tests/e2e/ --cov=src --cov-report=html
```

### E2E Test Example

```python
# tests/e2e/test_full_pipeline.py

import pytest
from sqlalchemy.orm import Session
from src.scrapers.manager import ScraperManager
from src.ai.filter import FilterAgent
from src.database import Listing


@pytest.mark.e2e
@pytest.mark.requires_docker
@pytest.mark.asyncio
async def test_scrape_to_notification_pipeline(async_db_session: Session):
    """
    Test full pipeline: Scrape → Database → AI Filter → Notification.

    Requires: Docker Compose test profile running
    """
    # 1. Scrape listings
    manager = ScraperManager()
    scrapers = manager.get_enabled_scrapers()

    all_listings = []
    for scraper in scrapers:
        listings = await scraper.scrape()
        all_listings.extend(listings)

    assert len(all_listings) > 0, "No listings scraped"

    # 2. Save to database
    for listing in all_listings[:5]:  # First 5 for test speed
        async_db_session.add(listing)
    await async_db_session.commit()

    # 3. AI filtering
    agent = FilterAgent()
    criteria = {
        "price": {"min": 800, "max": 1500},
        "size": {"min": 50},
        "bedrooms": {"min": 1},
    }

    for listing in all_listings[:5]:
        score = await agent.score_listing(listing, criteria)
        listing.ai_score = score
        async_db_session.add(listing)

    await async_db_session.commit()

    # 4. Verify pipeline
    high_score_listings = await async_db_session.execute(
        "SELECT * FROM listings WHERE ai_score >= 70"
    )

    assert high_score_listings.rowcount > 0, "No high-scoring listings found"
```

### Time Mocking for APScheduler

Test scheduled tasks without waiting:

```python
@pytest.mark.unit
def test_scheduler_runs_on_interval(frozen_time):
    """Test scraper runs every 15 minutes."""
    from src.scheduler import ScraperScheduler

    scheduler = ScraperScheduler()
    scheduler.start()

    # Freeze time at 12:00
    frozen_time.freeze("2024-01-01 12:00:00")

    # Fast-forward 15 minutes
    frozen_time.tick(delta=timedelta(minutes=15))

    # Verify task ran
    assert scheduler.last_run_time == "2024-01-01 12:15:00"
```

---

## Testing Telegram Bot

### Enhanced Fixtures for python-telegram-bot v20.8

python-telegram-bot v20.8 requires unfrozen mock objects:

```python
# tests/unit/test_telegram.py

import pytest
from src.telegram.commands import handle_pause


@pytest.mark.telegram
@pytest.mark.asyncio
async def test_pause_command(mock_telegram_update_with_args, mock_telegram_bot):
    """Test /pause 2h command."""
    # Update fixture provides unfrozen Update with "/pause 2h" text
    update = mock_telegram_update_with_args

    # Mock context
    context = Mock()
    context.bot = mock_telegram_bot

    # Execute command
    await handle_pause(update, context)

    # Verify bot response
    mock_telegram_bot.send_message.assert_called_once()
    call_args = mock_telegram_bot.send_message.call_args
    assert "paused for 2 hours" in call_args.kwargs["text"].lower()
```

### Callback Query Testing

```python
@pytest.mark.telegram
@pytest.mark.asyncio
async def test_favorite_button(mock_callback_query, mock_telegram_bot):
    """Test inline button for favoriting a listing."""
    # Callback query fixture provides unfrozen callback with data="favorite_12345"
    update = mock_callback_query

    context = Mock()
    context.bot = mock_telegram_bot

    # Execute callback handler
    await handle_favorite_callback(update, context)

    # Verify database updated
    # Verify bot answered callback
    mock_telegram_bot.answer_callback_query.assert_called_once()
```

---

## Shared Fixtures

All fixtures defined in `tests/conftest.py` (180+ lines):

### Database Fixtures

```python
# Async database session for tests
async def test_with_db(async_db_session):
    listing = Listing(external_id="test_123", source="test", price=1200)
    async_db_session.add(listing)
    await async_db_session.commit()

    # Query
    result = await async_db_session.execute("SELECT * FROM listings WHERE external_id='test_123'")
    assert result.rowcount == 1
```

### Mock AI Fixtures

```python
# Mock Anthropic API
def test_ai_filter(mock_ai_client):
    # mock_ai_client returns score=75, reasoning="Test"
    agent = FilterAgent(client=mock_ai_client)
    score = await agent.score_listing(listing, criteria)
    assert score == 75
```

### VCR.py Fixtures

```python
# Automatic VCR.py configuration
@pytest.mark.vcr
def test_with_vcr():
    # VCR.py automatically records/replays HTTP
    pass
```

### respx Fixtures

```python
# HTTP mocking
def test_with_respx(mock_httpx_client):
    mock_httpx_client.get("https://example.com").mock(
        return_value=Response(200, text="Mock response")
    )
```

See `tests/conftest.py` for complete fixture list.

---

## Running Tests

### Basic Test Runs

```bash
# All tests
pytest

# Verbose output
pytest -v

# Stop on first failure
pytest -x

# Show print statements
pytest -s

# Run specific file
pytest tests/unit/test_scrapers.py

# Run specific test
pytest tests/unit/test_scrapers.py::test_price_parsing -v
```

### Coverage Reports

```bash
# Generate HTML coverage report
pytest --cov=src --cov-report=html tests/

# View in browser
open htmlcov/index.html

# Terminal coverage summary
pytest --cov=src --cov-report=term tests/

# Coverage for specific module
pytest --cov=src/scrapers tests/unit/test_scrapers.py
```

### Marker-Based Testing

```bash
# Run only unit tests (fast)
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Run scraper tests only
pytest -m scraper

# Run multiple markers
pytest -m "unit or integration"
```

### Docker Testing

```bash
# Run all integration/E2E tests with Docker
docker-compose --profile test up --abort-on-container-exit

# Run specific test directory
docker-compose --profile test run test-runner pytest tests/integration/ -v

# With coverage
docker-compose --profile test run test-runner pytest --cov=src --cov-report=html

# Cleanup
docker-compose --profile test down -v
```

---

## Best Practices

### 1. Test Naming

```python
# Good - descriptive
def test_idealista_parses_price_from_euro_format():
def test_filter_rejects_listings_above_max_price():
def test_telegram_bot_sends_photo_with_listing():

# Bad - unclear
def test1():
def test_stuff():
def test_it_works():
```

### 2. Arrange-Act-Assert Pattern

```python
def test_something():
    # Arrange - setup test data
    scraper = IdealistaScraper()
    html = "<article>...</article>"

    # Act - execute the code being tested
    result = scraper.parse(html)

    # Assert - verify the outcome
    assert result.price == 1200
    assert result.size == 75
```

### 3. Use Fixtures for Reusable Data

```python
@pytest.fixture
def sample_listing():
    """Reusable listing data."""
    return Listing(
        external_id="test_123",
        source="test",
        price=1200,
        size=75,
        bedrooms=2
    )

def test_with_fixture(sample_listing):
    assert sample_listing.price == 1200
```

### 4. One Test, One Concept

```python
# Good - focused tests
def test_price_parsing():
    assert parse_price("1.200€") == 1200

def test_size_parsing():
    assert parse_size("75m²") == 75

# Avoid - testing too many things
def test_everything():
    assert parse_price("1.200€") == 1200
    assert parse_size("75m²") == 75
    assert parse_bedrooms("2 hab") == 2
    # ...10 more assertions
```

### 5. Deterministic Tests

```python
# Good - deterministic
def test_fixed_data():
    listing = Listing(price=1200)
    assert listing.price == 1200

# Bad - flaky (time-dependent)
def test_recent_listing():
    listing = create_listing()
    assert listing.created_at == datetime.now()  # Will fail sometimes
```

### 6. Test Error Handling

```python
@pytest.mark.unit
async def test_scraper_handles_404():
    """Test graceful handling of 404 responses."""
    mock_httpx_client.get("https://example.com").mock(
        return_value=Response(404, text="Not Found")
    )

    scraper = Scraper()
    # Should not crash, should log error
    with pytest.raises(ScraperError, match="404"):
        await scraper.scrape()
```

---

## Debugging Failed Tests

### Verbose Output

```bash
# Detailed output with locals
pytest tests/test_scrapers.py::test_price_parsing -vv -s

# Show full diff for assertion errors
pytest --tb=long

# Drop into debugger on failure
pytest --pdb

# Show local variables
pytest -l
```

### Rerun Failed Tests

```bash
# Rerun only tests that failed last time
pytest --lf

# Rerun failed first, then all
pytest --ff
```

### Test-Specific Logging

```python
import logging

def test_with_logging(caplog):
    """Capture log output in tests."""
    caplog.set_level(logging.DEBUG)

    # Run code that logs
    scraper.scrape()

    # Assert log messages
    assert "Found 10 listings" in caplog.text
```

---

## CI/CD Integration

### GitHub Actions

```yaml
# .github/workflows/test.yml

name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:14-alpine
        env:
          POSTGRES_PASSWORD: password
          POSTGRES_DB: lugar_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt

      - name: Run tests
        run: |
          pytest tests/ --cov=src --cov-report=xml --cov-report=term
        env:
          DATABASE_URL: postgresql://postgres:password@localhost:5432/lugar_test

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## Testing Checklist

Before committing code:

- [ ] All new functions have unit tests
- [ ] All edge cases covered (missing data, errors, empty results)
- [ ] Error handling tested
- [ ] Async functions use `@pytest.mark.asyncio`
- [ ] No hardcoded test data (use fixtures)
- [ ] Tests are deterministic (no random failures)
- [ ] Coverage > 80% for new code
- [ ] All tests pass locally: `pytest`
- [ ] Integration tests pass: `pytest -m integration`
- [ ] No skipped tests without documented reason
- [ ] VCR.py cassettes reviewed for sensitive data
- [ ] Docker tests pass: `docker-compose --profile test up`

---

## Next Steps

- [Testing Best Practices](./08-testing-best-practices.md) - Advanced patterns & anti-bot workarounds
- [Code Standards](./05-code-standards.md) - Style guide
- [Local Setup](./01-local-setup.md) - Development environment

---

**Documentation**:
- VCR.py cassettes: See `tests/cassettes/README.md`
- Static fixtures: See `tests/fixtures/README.md`
- All fixtures: See `tests/conftest.py`

**External Resources**:
- [pytest Documentation](https://docs.pytest.org/)
- [VCR.py Documentation](https://vcrpy.readthedocs.io/)
- [respx Documentation](https://lundberg.github.io/respx/)
- [python-telegram-bot Testing](https://docs.python-telegram-bot.org/en/stable/testing.html)
