# Testing Strategy

Comprehensive testing approach for Lugar.

## Overview

Lugar uses a multi-layered testing strategy:

1. **Unit Tests** - Individual functions and methods
2. **Integration Tests** - Component interactions
3. **End-to-End Tests** - Full workflows
4. **Manual Testing** - Real-world validation

## Test Framework

We use **pytest** with async support:

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov pytest-mock

# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html tests/

# Run specific test file
pytest tests/test_scrapers.py -v

# Run specific test
pytest tests/test_scrapers.py::test_idealista_price_parsing -v
```

## Project Test Structure

```
tests/
├── __init__.py
├── conftest.py              # Shared fixtures
├── test_scrapers.py         # Scraper tests
├── test_ai.py              # AI agent tests
├── test_telegram.py        # Telegram bot tests
├── test_database.py        # Database tests
├── integration/            # Integration tests
│   ├── test_scraping_pipeline.py
│   └── test_end_to_end.py
└── fixtures/               # Test data
    ├── sample_html/
    │   ├── idealista_search.html
    │   └── fotocasa_detail.html
    └── sample_data.json
```

## Unit Tests

### Testing Scrapers

```python
# tests/test_scrapers.py

import pytest
from src.scrapers.idealista import IdealistaScraper
from src.database import Listing

class TestIdealistaScraper:
    """Unit tests for Idealista scraper"""

    @pytest.fixture
    def scraper(self):
        """Create scraper instance for tests"""
        return IdealistaScraper()

    def test_parse_price(self, scraper):
        """Test price extraction from various formats"""
        assert scraper._parse_price("1.200 €/mes") == 1200
        assert scraper._parse_price("850€") == 850
        assert scraper._parse_price("1,500 EUR") == 1500

    def test_parse_size(self, scraper):
        """Test size extraction"""
        assert scraper._parse_size("75 m²") == 75
        assert scraper._parse_size("120m2") == 120
        assert scraper._parse_size("90 sq m") == 90

    def test_parse_bedrooms(self, scraper):
        """Test bedroom extraction"""
        assert scraper._parse_number("2 habitaciones") == 2
        assert scraper._parse_number("1 hab") == 1
        assert scraper._parse_number("Estudio") == 0

    @pytest.mark.asyncio
    async def test_parse_listing_card_valid_html(self, scraper):
        """Test parsing a valid listing card"""
        html = """
        <div class="item" data-adid="12345">
            <a href="/inmueble/12345">
                <span class="item-price">1.200 €/mes</span>
                <span class="item-detail">75 m² · 2 hab.</span>
            </a>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        card = soup.select_one('.item')

        listing = await scraper._parse_listing_card(card)

        assert listing is not None
        assert listing.external_id == "12345"
        assert listing.price == 1200
        assert listing.size == 75
        assert listing.bedrooms == 2

    @pytest.mark.asyncio
    async def test_parse_listing_card_missing_data(self, scraper):
        """Test graceful handling of missing data"""
        html = """
        <div class="item" data-adid="99999">
            <span class="item-price">Precio a consultar</span>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        card = soup.select_one('.item')

        listing = await scraper._parse_listing_card(card)

        # Should still create listing, with default/missing values
        assert listing is None or listing.price == 0

    @pytest.mark.asyncio
    async def test_scrape_with_fixture(self, scraper, sample_idealista_html):
        """Test full scrape using fixture HTML"""
        listings = await scraper._parse_search_results(sample_idealista_html)

        assert len(listings) > 0
        assert all(isinstance(l, Listing) for l in listings)
        assert all(l.source == "idealista" for l in listings)
```

### Testing AI Agents

```python
# tests/test_ai.py

import pytest
from src.ai.filter import FilterAgent
from src.database import Listing
from datetime import datetime

class TestFilterAgent:
    """Unit tests for AI filtering agent"""

    @pytest.fixture
    def agent(self):
        return FilterAgent()

    @pytest.fixture
    def sample_listing(self):
        return Listing(
            external_id="test123",
            source="test",
            url="https://example.com/test123",
            title="Bonito piso en Eixample",
            description="Piso luminoso con balcón",
            price=1200,
            size=70,
            bedrooms=2,
            bathrooms=1,
            neighborhood="Eixample",
            features=["balcón", "ascensor"],
            first_seen=datetime.utcnow()
        )

    @pytest.mark.asyncio
    async def test_basic_filtering(self, agent, sample_listing):
        """Test basic price/size filtering"""
        criteria = {
            "price": {"min": 800, "max": 1500},
            "size": {"min": 60}
        }

        score = await agent.score_listing(sample_listing, criteria)

        assert 0 <= score <= 100
        assert score > 50  # Should match basic criteria

    @pytest.mark.asyncio
    async def test_listing_outside_criteria(self, agent, sample_listing):
        """Test rejection of listings outside criteria"""
        sample_listing.price = 2500  # Way too expensive

        criteria = {
            "price": {"min": 800, "max": 1500}
        }

        score = await agent.score_listing(sample_listing, criteria)

        assert score < 30  # Should score poorly

    @pytest.mark.asyncio
    async def test_natural_language_filter(self, agent, sample_listing):
        """Test natural language criteria"""
        criteria = {
            "natural_language": [
                "Must have balcony or terrace",
                "Prefer quiet streets",
                "Near metro"
            ]
        }

        score, reasoning = await agent.score_listing_with_reasoning(
            sample_listing,
            criteria
        )

        assert isinstance(score, int)
        assert isinstance(reasoning, str)
        assert len(reasoning) > 0

    @pytest.mark.asyncio
    async def test_ai_api_failure_handling(self, agent, sample_listing, mocker):
        """Test graceful handling of AI API failures"""
        # Mock AI API to raise exception
        mocker.patch.object(
            agent,
            '_call_ai_api',
            side_effect=Exception("API Error")
        )

        criteria = {"price": {"min": 800, "max": 1500}}

        # Should fall back to basic filtering, not crash
        score = await agent.score_listing(sample_listing, criteria)

        assert isinstance(score, int)
```

### Testing Telegram Bot

```python
# tests/test_telegram.py

import pytest
from src.telegram.bot import LugarBot
from src.telegram.commands import handle_start, handle_status
from telegram import Update, User, Chat, Message
from telegram.ext import ContextTypes

class TestTelegramBot:
    """Tests for Telegram bot functionality"""

    @pytest.fixture
    def mock_update(self):
        """Create a mock Telegram update"""
        user = User(id=123, first_name="Test", is_bot=False)
        chat = Chat(id=123, type="private")
        message = Message(
            message_id=1,
            date=None,
            chat=chat,
            from_user=user,
            text="/start"
        )
        return Update(update_id=1, message=message)

    @pytest.mark.asyncio
    async def test_start_command(self, mock_update, mocker):
        """Test /start command"""
        mock_context = mocker.Mock()
        mock_context.bot.send_message = mocker.AsyncMock()

        await handle_start(mock_update, mock_context)

        # Verify welcome message was sent
        mock_context.bot.send_message.assert_called_once()
        call_args = mock_context.bot.send_message.call_args
        assert "Lugar" in call_args.kwargs['text']

    @pytest.mark.asyncio
    async def test_status_command(self, mock_update, mocker):
        """Test /status command"""
        mock_context = mocker.Mock()
        mock_context.bot.send_message = mocker.AsyncMock()

        await handle_status(mock_update, mock_context)

        # Verify status was sent
        mock_context.bot.send_message.assert_called_once()
```

## Integration Tests

### Testing Scraping Pipeline

```python
# tests/integration/test_scraping_pipeline.py

import pytest
from src.scrapers.manager import ScraperManager
from src.database import SessionLocal, Listing
from src.ai.filter import FilterAgent

@pytest.mark.integration
@pytest.mark.asyncio
async def test_full_scraping_pipeline():
    """Test: scrape → save → filter → score"""

    # 1. Scrape listings
    manager = ScraperManager()
    scrapers = manager.get_enabled_scrapers()
    assert len(scrapers) > 0

    all_listings = []
    for scraper in scrapers:
        listings = await scraper.scrape()
        all_listings.extend(listings)

    assert len(all_listings) > 0

    # 2. Save to database
    db = SessionLocal()
    for listing in all_listings[:5]:  # Just first 5 for test
        db.add(listing)
    db.commit()

    # 3. Filter and score
    agent = FilterAgent()
    criteria = {
        "price": {"min": 800, "max": 1500},
        "size": {"min": 50}
    }

    for listing in all_listings[:5]:
        score = await agent.score_listing(listing, criteria)
        listing.ai_score = score
        db.add(listing)

    db.commit()

    # 4. Verify
    saved_listings = db.query(Listing).filter(
        Listing.ai_score.isnot(None)
    ).all()

    assert len(saved_listings) > 0
    assert all(0 <= l.ai_score <= 100 for l in saved_listings)

    db.close()
```

## Fixtures

### Shared Fixtures (`conftest.py`)

```python
# tests/conftest.py

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database import Base
from pathlib import Path

@pytest.fixture(scope="session")
def test_db():
    """Create a test database"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(bind=engine)
    yield TestingSessionLocal
    Base.metadata.drop_all(engine)

@pytest.fixture
def db_session(test_db):
    """Provide a database session for each test"""
    session = test_db()
    yield session
    session.close()

@pytest.fixture
def sample_idealista_html():
    """Load sample Idealista HTML for testing"""
    fixture_path = Path("tests/fixtures/sample_html/idealista_search.html")
    return fixture_path.read_text()

@pytest.fixture
def sample_fotocasa_html():
    """Load sample Fotocasa HTML for testing"""
    fixture_path = Path("tests/fixtures/sample_html/fotocasa_detail.html")
    return fixture_path.read_text()

@pytest.fixture
def sample_listing_data():
    """Load sample listing JSON data"""
    import json
    fixture_path = Path("tests/fixtures/sample_data.json")
    return json.loads(fixture_path.read_text())
```

## Mocking External Services

### Mocking AI API Calls

```python
@pytest.fixture
def mock_anthropic_api(mocker):
    """Mock Anthropic API calls"""
    mock_response = {
        "score": 85,
        "reasoning": "Great match! Affordable, good size, nice neighborhood."
    }

    mocker.patch(
        'src.ai.filter.FilterAgent._call_ai_api',
        return_value=mock_response
    )
```

### Mocking HTTP Requests

```python
@pytest.fixture
def mock_httpx(mocker):
    """Mock httpx requests"""
    mock_response = mocker.Mock()
    mock_response.text = "<html>...</html>"
    mock_response.status_code = 200

    mocker.patch(
        'httpx.AsyncClient.get',
        return_value=mock_response
    )
```

## Running Tests

### Basic Test Runs

```bash
# All tests
pytest

# Verbose output
pytest -v

# Stop on first failure
pytest -x

# Run tests matching pattern
pytest -k "test_price"

# Show print statements
pytest -s
```

### Coverage Reports

```bash
# Generate coverage report
pytest --cov=src --cov-report=html tests/

# View in browser
open htmlcov/index.html

# Coverage for specific module
pytest --cov=src/scrapers tests/test_scrapers.py
```

### CI/CD Integration

```yaml
# .github/workflows/test.yml

name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov

      - name: Run tests
        run: pytest --cov=src --cov-report=xml tests/

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Best Practices

### 1. Test Naming

```python
# Good
def test_idealista_parses_price_correctly():
def test_filter_rejects_overpriced_listings():

# Bad
def test1():
def test_stuff():
```

### 2. Arrange-Act-Assert Pattern

```python
def test_something():
    # Arrange - setup
    scraper = IdealistaScraper()
    html = "<html>...</html>"

    # Act - execute
    result = scraper.parse(html)

    # Assert - verify
    assert result is not None
    assert result.price == 1200
```

### 3. One Assertion Per Test

```python
# Good - focused
def test_price_parsing():
    assert parse_price("1.200€") == 1200

def test_size_parsing():
    assert parse_size("75m²") == 75

# Okay - related assertions
def test_listing_creation():
    listing = create_listing()
    assert listing.price > 0
    assert listing.size > 0
```

### 4. Use Fixtures for Reusable Data

```python
@pytest.fixture
def sample_listing():
    return Listing(
        external_id="test",
        price=1200,
        size=75
    )

def test_with_fixture(sample_listing):
    assert sample_listing.price == 1200
```

## Testing Checklist

Before committing code:

- [ ] All new functions have unit tests
- [ ] All edge cases covered
- [ ] Error handling tested
- [ ] Async functions use `@pytest.mark.asyncio`
- [ ] No hardcoded data (use fixtures)
- [ ] Tests are deterministic (no random failures)
- [ ] Coverage > 80%
- [ ] All tests pass locally
- [ ] No skipped tests without reason

## Debugging Failed Tests

```bash
# Run single test with detailed output
pytest tests/test_scrapers.py::test_price_parsing -vv -s

# Drop into debugger on failure
pytest --pdb

# Show local variables on failure
pytest -l

# Rerun only failed tests
pytest --lf
```

## Next Steps

- [Code Standards](./05-code-standards.md)
- [Project Structure](./02-project-structure.md)
- [Local Setup](./01-local-setup.md)
