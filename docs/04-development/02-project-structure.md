# Project Structure

Understanding the Lugar codebase organization.

## Directory Layout

```
lugar/
├── src/                      # Source code
│   ├── __init__.py
│   ├── main.py              # Application entry point
│   ├── config.py            # Configuration management
│   ├── database.py          # Database models & session
│   │
│   ├── scrapers/            # Web scraping modules
│   │   ├── __init__.py
│   │   ├── base.py          # Base scraper class
│   │   ├── idealista.py     # Idealista scraper
│   │   ├── fotocasa.py      # Fotocasa scraper
│   │   └── manager.py       # Scraper orchestration
│   │
│   ├── ai/                  # AI agents
│   │   ├── __init__.py
│   │   ├── filter.py        # Smart filtering agent
│   │   ├── analyzer.py      # Listing analysis agent
│   │   └── chat.py          # Chat interface agent
│   │
│   └── telegram/            # Telegram bot
│       ├── __init__.py
│       ├── bot.py           # Bot setup & handlers
│       ├── commands.py      # Command implementations
│       └── formatters.py    # Message formatting
│
├── config/                  # Configuration files
│   ├── preferences.json     # Search criteria
│   └── scrapers.json        # Scraper configs
│
├── migrations/              # Database migrations (Alembic)
│   ├── versions/
│   └── env.py
│
├── tests/                   # Test suite
│   ├── __init__.py
│   ├── test_scrapers.py
│   ├── test_ai.py
│   └── test_telegram.py
│
├── docs/                    # Documentation
│   ├── 01-getting-started/
│   ├── 02-architecture/
│   ├── 03-features/
│   ├── 04-development/
│   ├── 05-deployment/
│   ├── 06-api-reference/
│   └── 07-guides/
│
├── logs/                    # Application logs (gitignored)
├── scraped_data/           # Cached HTML (gitignored)
│
├── .env                     # Local environment variables (gitignored)
├── .env.example            # Environment template
├── requirements.txt        # Python dependencies
├── docker-compose.yml      # Local dev setup
├── Dockerfile              # Production container
└── README.md              # Project overview
```

## Core Modules

### `src/main.py`

Application entry point that:

- Loads configuration
- Initializes database
- Starts scraper scheduler
- Launches Telegram bot
- Coordinates all services

### `src/config.py`

Configuration management using `pydantic-settings`:

- Loads environment variables
- Validates configuration
- Provides typed config objects
- Manages secrets securely

### `src/database.py`

Database layer using SQLAlchemy:

- ORM models for all tables
- Session management
- Connection pooling
- Migration support via Alembic

## Scrapers Module

### `src/scrapers/base.py`

Abstract base class defining scraper interface:

```python
class BaseScraper(ABC):
    @abstractmethod
    async def scrape(self) -> List[Listing]:
        """Scrape listings from source"""
        pass

    @abstractmethod
    async def parse_listing(self, html: str) -> Listing:
        """Parse HTML into Listing object"""
        pass
```

### `src/scrapers/idealista.py`

Idealista-specific implementation:

- URL construction from search criteria
- HTML parsing with BeautifulSoup
- Anti-bot detection handling
- Rate limiting

### `src/scrapers/manager.py`

Orchestrates all scrapers:

- Schedules scraping jobs
- Coordinates multiple sources
- Deduplicates listings
- Handles errors gracefully

## AI Module

### `src/ai/filter.py`

Smart filtering using Claude API:

- Converts natural language criteria to filters
- Evaluates listings against preferences
- Assigns match scores (0-100)
- Explains reasoning

### `src/ai/analyzer.py`

Deep listing analysis:

- Identifies red flags
- Assesses price fairness
- Provides neighborhood insights
- Generates summaries

### `src/ai/chat.py`

Conversational interface:

- Answers questions about listings
- Provides recommendations
- Explains AI decisions
- Natural language queries

## Telegram Module

### `src/telegram/bot.py`

Bot initialization and handler registration:

- Sets up `python-telegram-bot`
- Registers command handlers
- Manages conversation states
- Error handling

### `src/telegram/commands.py`

Command implementations:

- `/start` - Welcome message
- `/status` - System status
- `/pause` - Pause notifications
- `/resume` - Resume notifications
- `/criteria` - Show search criteria

### `src/telegram/formatters.py`

Message formatting utilities:

- Listing cards with rich formatting
- Markdown/HTML formatting
- Photo attachments
- Inline keyboards

## Database Models

### `Listing` Model

Represents an apartment listing:

```python
class Listing(Base):
    __tablename__ = 'listings'

    id: int
    external_id: str          # ID from source site
    source: str               # idealista, fotocasa, etc.
    url: str
    title: str
    description: str
    price: Decimal
    size: int
    bedrooms: int
    bathrooms: int
    neighborhood: str
    address: str
    lat: float
    lng: float
    features: dict            # JSON field
    photos: List[str]         # JSON array
    posted_date: datetime
    scraped_at: datetime
    first_seen: datetime
    ai_score: int             # 0-100
    ai_reasoning: str
    notified: bool
    favorite: bool
```

### `ScrapingRun` Model

Tracks scraping job history:

```python
class ScrapingRun(Base):
    __tablename__ = 'scraping_runs'

    id: int
    source: str
    started_at: datetime
    completed_at: datetime
    listings_found: int
    new_listings: int
    errors: int
    status: str  # success, failed, partial
```

### `UserPreference` Model

Stores search criteria (future multi-user support):

```python
class UserPreference(Base):
    __tablename__ = 'user_preferences'

    id: int
    user_id: str              # Telegram user ID
    criteria: dict            # JSON field
    active: bool
    created_at: datetime
    updated_at: datetime
```

## Configuration Files

### `config/preferences.json`

Search criteria in JSON format:

- Price range
- Size requirements
- Location preferences
- Must-have features
- Natural language filters

### `config/scrapers.json`

Scraper configuration:

- Enabled sources
- Scraping intervals
- Rate limits
- Custom parameters per source

## Testing Structure

### Unit Tests

- `tests/test_scrapers.py` - Scraper logic
- `tests/test_ai.py` - AI agents
- `tests/test_telegram.py` - Bot commands

### Integration Tests

- Database operations
- End-to-end scraping pipeline
- Telegram bot interactions

### Fixtures

- Sample HTML responses
- Mock listing data
- Database fixtures

## Logging

Structured logging using Python's `logging` module:

```python
# Log levels
DEBUG   - Detailed diagnostic info
INFO    - General informational messages
WARNING - Warning messages
ERROR   - Error messages
CRITICAL - Critical failures

# Log files (in logs/ directory)
logs/lugar.log              # Main application log
logs/scrapers.log           # Scraping activity
logs/ai.log                 # AI agent decisions
logs/telegram.log           # Telegram bot activity
```

## Environment Variables

Managed via `.env` file (see `.env.example`):

```bash
# Required
DATABASE_URL=postgresql://...
TELEGRAM_BOT_TOKEN=123456789:ABC...
TELEGRAM_CHAT_ID=123456789

# Optional
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
LOG_LEVEL=INFO
SCRAPE_INTERVAL_MINUTES=30
```

## Development Workflow

### 1. Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Setup database
alembic upgrade head

# Run application
python -m src.main
```

### 2. Adding a New Scraper

1. Create `src/scrapers/newsource.py`
2. Extend `BaseScraper`
3. Implement `scrape()` and `parse_listing()`
4. Add config to `config/scrapers.json`
5. Register in `src/scrapers/manager.py`

### 3. Running Tests

```bash
# All tests
pytest

# Specific module
pytest tests/test_scrapers.py

# With coverage
pytest --cov=src tests/
```

### 4. Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Code Organization Principles

### 1. Separation of Concerns

- Scrapers only scrape (no AI logic)
- AI agents only analyze (no scraping)
- Telegram bot only handles UI (no business logic)

### 2. Single Responsibility

Each module has one clear purpose:

- `scrapers/` - Data acquisition
- `ai/` - Intelligence & analysis
- `telegram/` - User interface
- `database.py` - Data persistence

### 3. Dependency Injection

Configuration and dependencies passed explicitly:

```python
# Good
scraper = IdealistaScraper(config=config, db=db)

# Bad (hidden dependencies)
scraper = IdealistaScraper()
```

### 4. Type Hints

All functions use Python type hints:

```python
async def scrape_listings(
    source: str,
    criteria: SearchCriteria
) -> List[Listing]:
    ...
```

### 5. Async/Await

Use async for I/O operations:

- HTTP requests (scraping)
- Database queries
- API calls (AI)
- Telegram API

## Next Steps

- [Adding Scrapers](./03-adding-scrapers.md) - Extend to new listing sources
- [Testing](./04-testing.md) - Testing strategy
- [Code Standards](./05-code-standards.md) - Style guide
- [Architecture Overview](../02-architecture/01-system-overview.md) - High-level design
