# Code Standards

Code style guide and best practices for Lugar development.

## Python Style Guide

We follow **PEP 8** with some modifications. Use `black` for auto-formatting.

### Formatting

```bash
# Format all code with black
black src/ tests/

# Check style with flake8
flake8 src/ tests/

# Type checking with mypy
mypy src/
```

Install linting tools:

```bash
pip install black flake8 mypy isort
```

### Configuration

**pyproject.toml:**

```toml
[tool.black]
line-length = 100
target-version = ['py311']

[tool.isort]
profile = "black"
line_length = 100

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
```

## Naming Conventions

### Variables and Functions

```python
# snake_case for variables and functions
listing_price = 1200
def parse_listing_data():
    pass

# UPPERCASE for constants
MAX_PRICE = 2000
SCRAPE_INTERVAL_SECONDS = 1800
```

### Classes

```python
# PascalCase for classes
class IdealistaScraper:
    pass

class FilterAgent:
    pass
```

### Files and Modules

```python
# snake_case for file names
# src/scrapers/idealista.py
# src/ai/filter_agent.py
```

### Private Methods

```python
class Scraper:
    def scrape(self):  # Public method
        html = self._fetch_page()  # Private method (leading underscore)
        return self._parse(html)

    def _fetch_page(self):  # Private
        pass

    def _parse(self, html):  # Private
        pass
```

## Type Hints

**Always use type hints** for function signatures:

```python
# Good
from typing import List, Optional, Dict
from datetime import datetime

def parse_price(price_text: str) -> int:
    """Extract price from text"""
    return int(''.join(c for c in price_text if c.isdigit()))

async def scrape_listings(
    source: str,
    max_pages: int = 5
) -> List[Listing]:
    """Scrape listings from source"""
    pass

# Bad (no type hints)
def parse_price(price_text):
    return int(''.join(c for c in price_text if c.isdigit()))
```

## Docstrings

Use **Google-style docstrings**:

```python
def score_listing(listing: Listing, criteria: Dict) -> int:
    """
    Score a listing against user criteria using AI.

    Args:
        listing: The apartment listing to score
        criteria: User's search criteria dict

    Returns:
        Score from 0-100 indicating match quality

    Raises:
        ValueError: If listing is missing required fields
        APIError: If AI service is unavailable

    Example:
        >>> listing = Listing(price=1200, size=75)
        >>> criteria = {"price": {"max": 1500}}
        >>> score = score_listing(listing, criteria)
        >>> assert 0 <= score <= 100
    """
    pass
```

### Class Docstrings

```python
class IdealistaScraper(BaseScraper):
    """
    Scraper for Idealista.com apartment listings.

    Idealista is the largest property portal in Spain. This scraper
    handles both search results and individual listing pages.

    Attributes:
        SOURCE_NAME: Identifier for this scraper ("idealista")
        BASE_URL: Base URL of the site

    Example:
        >>> scraper = IdealistaScraper()
        >>> listings = await scraper.scrape()
        >>> len(listings)
        42
    """
    SOURCE_NAME = "idealista"
```

## Error Handling

### Specific Exceptions

```python
# Good - specific exception types
try:
    listing = await scraper.scrape()
except httpx.TimeoutException:
    logger.error("Request timed out")
except httpx.HTTPError as e:
    logger.error(f"HTTP error: {e.status_code}")
except Exception as e:
    logger.exception("Unexpected error")

# Bad - catching everything
try:
    listing = await scraper.scrape()
except:  # Too broad!
    pass
```

### Logging Errors

```python
import logging

logger = logging.getLogger(__name__)

# Log with context
try:
    listing = parse_listing(html)
except Exception as e:
    logger.error(
        f"Failed to parse listing {external_id}",
        exc_info=True,  # Include stack trace
        extra={"external_id": external_id, "source": source}
    )
```

### Custom Exceptions

```python
# src/exceptions.py

class LugarException(Exception):
    """Base exception for Lugar"""
    pass

class ScraperException(LugarException):
    """Raised when scraping fails"""
    pass

class AIException(LugarException):
    """Raised when AI processing fails"""
    pass

# Usage
from src.exceptions import ScraperException

if not listings:
    raise ScraperException(f"No listings found from {source}")
```

## Async/Await

### Always Use async for I/O

```python
# Good - async for I/O operations
async def fetch_page(url: str) -> str:
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.text

async def scrape(self) -> List[Listing]:
    html = await self.fetch_page(url)
    return await self.parse(html)

# Bad - blocking I/O
def fetch_page(url: str) -> str:
    import requests
    return requests.get(url).text  # Blocks!
```

### Concurrent Execution

```python
import asyncio

# Run multiple scrapers concurrently
async def scrape_all_sources():
    scrapers = [IdealistaScraper(), FotocasaScraper()]

    # Execute concurrently
    results = await asyncio.gather(
        *[scraper.scrape() for scraper in scrapers]
    )

    return [listing for result in results for listing in result]
```

## Database Operations

### Session Management

```python
# Good - context manager ensures cleanup
from src.database import SessionLocal

def save_listings(listings: List[Listing]):
    db = SessionLocal()
    try:
        for listing in listings:
            db.add(listing)
        db.commit()
    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()

# Better - use context manager
from contextlib import contextmanager

@contextmanager
def get_db_session():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

# Usage
with get_db_session() as db:
    db.add(listing)
```

### Avoiding N+1 Queries

```python
# Bad - N+1 query problem
listings = db.query(Listing).all()
for listing in listings:
    photos = listing.photos  # Separate query each time!

# Good - eager loading
from sqlalchemy.orm import joinedload

listings = db.query(Listing).options(
    joinedload(Listing.photos)
).all()
```

## Configuration Management

### Use pydantic-settings

```python
# src/config.py

from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application settings from environment variables"""

    # Database
    database_url: str

    # Telegram
    telegram_bot_token: str
    telegram_chat_id: int

    # AI (optional)
    anthropic_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None

    # Scraping
    scrape_interval_minutes: int = 30
    max_scrape_pages: int = 5

    # Logging
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False

# Usage
settings = Settings()
```

### Never Hardcode Secrets

```python
# Bad
TELEGRAM_TOKEN = "123456789:ABCdef..."  # Hardcoded!

# Good
from src.config import settings
TELEGRAM_TOKEN = settings.telegram_bot_token
```

## Logging

### Structured Logging

```python
import logging
import json

# Setup structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/lugar.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Log with context
logger.info(
    "Scraped listings",
    extra={
        "source": "idealista",
        "count": len(listings),
        "duration_seconds": elapsed
    }
)
```

### Log Levels

```python
logger.debug("Detailed diagnostic information")
logger.info("General informational messages")
logger.warning("Warning messages, but app continues")
logger.error("Error occurred, functionality affected")
logger.critical("Critical failure, app may crash")

# Include exceptions
try:
    do_something()
except Exception:
    logger.exception("An error occurred")  # Auto-includes traceback
```

## Security Best Practices

### Environment Variables

```python
# Never commit .env files
# Always use .env.example as template

# .env.example (committed)
DATABASE_URL=postgresql://user:password@localhost/dbname
TELEGRAM_BOT_TOKEN=your_token_here

# .env (gitignored)
DATABASE_URL=postgresql://realuser:realpass@localhost/realdb
TELEGRAM_BOT_TOKEN=123456789:ABCdef...
```

### Input Validation

```python
from pydantic import BaseModel, validator, Field

class SearchCriteria(BaseModel):
    """Validated search criteria"""

    price_min: int = Field(ge=0, le=10000)
    price_max: int = Field(ge=0, le=10000)
    bedrooms: int = Field(ge=0, le=10)

    @validator('price_max')
    def price_max_greater_than_min(cls, v, values):
        if 'price_min' in values and v < values['price_min']:
            raise ValueError('price_max must be >= price_min')
        return v
```

### SQL Injection Prevention

```python
# Good - parameterized queries (SQLAlchemy ORM)
listings = db.query(Listing).filter(
    Listing.price >= min_price,
    Listing.price <= max_price
).all()

# Bad - string interpolation
query = f"SELECT * FROM listings WHERE price >= {min_price}"  # SQL injection!
```

## Code Organization

### Single Responsibility Principle

```python
# Good - each function has one responsibility
def fetch_page(url: str) -> str:
    """Fetch HTML from URL"""
    pass

def parse_listings(html: str) -> List[Listing]:
    """Parse listings from HTML"""
    pass

def save_listings(listings: List[Listing]):
    """Save listings to database"""
    pass

# Bad - function does too much
def scrape_and_save(url: str):
    """Fetch, parse, validate, score, and save listings"""
    # Too many responsibilities!
    pass
```

### DRY (Don't Repeat Yourself)

```python
# Bad - repetition
price1 = int(''.join(c for c in text1 if c.isdigit()))
price2 = int(''.join(c for c in text2 if c.isdigit()))
price3 = int(''.join(c for c in text3 if c.isdigit()))

# Good - extract to function
def extract_number(text: str) -> int:
    return int(''.join(c for c in text if c.isdigit()))

price1 = extract_number(text1)
price2 = extract_number(text2)
price3 = extract_number(text3)
```

## Testing Standards

### Test File Naming

```python
# Test files mirror source structure
src/scrapers/idealista.py -> tests/test_scrapers.py
src/ai/filter.py -> tests/test_ai.py
```

### Test Function Naming

```python
# Descriptive test names
def test_idealista_parses_price_correctly():
def test_filter_rejects_overpriced_listings():
def test_telegram_bot_handles_invalid_command():
```

### Fixtures Over Setup

```python
# Good - use fixtures
@pytest.fixture
def sample_listing():
    return Listing(price=1200, size=75)

def test_something(sample_listing):
    assert sample_listing.price == 1200

# Avoid - setUp/tearDown
class TestSomething:
    def setUp(self):
        self.listing = Listing(price=1200)
```

## Git Commit Messages

### Conventional Commits

```bash
# Format: <type>(<scope>): <subject>

# Types
feat: New feature
fix: Bug fix
docs: Documentation
style: Formatting
refactor: Code restructuring
test: Tests
chore: Maintenance

# Examples
git commit -m "feat(scraper): add Fotocasa scraper"
git commit -m "fix(ai): handle missing description gracefully"
git commit -m "docs: update installation instructions"
git commit -m "test(scrapers): add integration tests"
```

### Good Commit Messages

```bash
# Good
fix(scraper): handle pagination when 'next' button is disabled

# Bad
fix bug
updated stuff
wip
```

## Code Review Checklist

Before submitting PR:

- [ ] Code follows PEP 8 (`black` formatted)
- [ ] All functions have type hints
- [ ] All public functions have docstrings
- [ ] No hardcoded values (use config)
- [ ] Proper error handling (specific exceptions)
- [ ] Logging added for important operations
- [ ] Tests written and passing
- [ ] No secrets committed
- [ ] Conventional commit messages
- [ ] Documentation updated if needed

## Performance Guidelines

### Avoid Blocking Operations

```python
# Bad - blocks async event loop
import time
async def slow_function():
    time.sleep(10)  # Blocks everything!

# Good - use async sleep
import asyncio
async def slow_function():
    await asyncio.sleep(10)
```

### Batch Database Operations

```python
# Bad - one commit per listing
for listing in listings:
    db.add(listing)
    db.commit()  # Slow!

# Good - bulk insert
for listing in listings:
    db.add(listing)
db.commit()  # Single transaction

# Better - bulk_insert_mappings
db.bulk_insert_mappings(Listing, [
    {'title': 'Apt 1', 'price': 1200},
    {'title': 'Apt 2', 'price': 1300},
])
db.commit()
```

### Limit API Calls

```python
# Cache frequently accessed data
from functools import lru_cache

@lru_cache(maxsize=128)
def get_neighborhood_info(name: str) -> dict:
    """Cached neighborhood lookup"""
    return fetch_from_api(name)
```

## Resources

- [PEP 8 Style Guide](https://pep8.org/)
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
- [Black Code Formatter](https://black.readthedocs.io/)
- [SQLAlchemy Best Practices](https://docs.sqlalchemy.org/en/20/orm/queryguide/index.html)

## Next Steps

- [Testing Guide](./04-testing.md)
- [Project Structure](./02-project-structure.md)
- [Adding Scrapers](./03-adding-scrapers.md)
