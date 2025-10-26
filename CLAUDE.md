# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Lugar** (Spanish for "place") is an AI-powered apartment finder for Barcelona currently in the **infrastructure-complete, implementation-starting phase**.

### Current Status

✅ **Complete**: Documentation (33 files), Docker setup, dependency management, pre-commit hooks (optimized), configuration system, test infrastructure
🔴 **Not Implemented**: All runtime Python code in src/ (only empty `__init__.py` stubs exist)

### What Lugar Does

1. **Scrapes** multiple apartment listing sites (Idealista, Fotocasa, Habitaclia)
2. **Filters** listings using AI that understands natural language criteria
3. **Analyzes** listings for red flags, fair pricing, and neighborhood insights
4. **Notifies** via Telegram instantly when matching apartments are found

### Primary Use Case

Personal tool for apartment hunting in Barcelona. Built for instant Telegram notifications when great apartments become available, with AI scoring based on natural language preferences.

## Tech Stack

### Core Technologies

**Backend:**
- Python 3.11+ (async/await throughout)
- FastAPI 0.109.0 (future REST API)
- SQLAlchemy 2.0.25 + PostgreSQL 14 (async support)
- APScheduler 3.10.4 (job scheduling)

**AI:**
- Anthropic Claude 0.18.1 (Haiku tier for cost efficiency ~$0.0005/listing)
- OpenAI GPT 1.12.0 (optional fallback)

**Scraping:**
- httpx 0.26.0 (async HTTP client, replaces requests)
- BeautifulSoup4 4.12.3 + lxml 5.1.0 (HTML parsing)
- Playwright 1.42.0 (for JavaScript-rendered sites)
- fake-useragent 1.4.0 (user agent rotation)
- aiolimiter 1.1.0 (async rate limiting - NEW)

**Notifications:**
- python-telegram-bot 20.8 (long-polling)

**Code Quality (Modern Stack - 2025):**
- **Ruff 0.8.4** (replaces Black, Flake8, isort, pyupgrade, Bandit)
- mypy 1.8.0 (strict type checking)
- Vulture 2.13 (dead code detection)
- interrogate 1.7.0 (docstring coverage ≥80%)
- pydocstyle 6.3.0 (Google-style docstrings)

**Testing:**
- pytest 7.4.4 + pytest-asyncio 0.23.4
- pytest-cov 4.1.0 (coverage ≥80%)
- pytest-mock 3.12.0, responses 0.25.0 (mocking - NEW)
- factory-boy 3.3.0, faker 22.0.0 (test data - NEW)

## Development Commands

### Quick Start

```bash
# One-time setup (creates venv, installs deps, sets up pre-commit)
make dev-install

# Start development environment
make docker-up        # Start PostgreSQL + services
make migrate          # Run database migrations
make test             # Verify everything works

# Daily workflow (MODERN STACK)
make format           # Ruff format + auto-fix (replaces black/isort)
make lint             # Ruff linting (replaces flake8)
make type-check       # mypy type checking
make test-cov         # Run tests with coverage
make quality          # Run ALL quality checks (lint, type-check, dead-code, docstring-coverage)
make ci               # CI simulation (format, lint, type-check, test)
```

### Makefile Commands (40+ targets)

**Testing:**
```bash
make test                 # All tests
make test-cov            # With HTML coverage report (htmlcov/index.html)
make test-watch          # Watch mode (pytest-watch)
make test-unit           # Unit tests only (-m unit)
make test-integration    # Integration tests only (-m integration)
make test-scraper        # Scraper tests only (-m scraper)
```

**Code Quality (Modern Stack with Ruff):**
```bash
make format              # Ruff format + auto-fix
make lint                # Ruff linting check
make type-check          # mypy (strict mode)
make dead-code           # Vulture dead code detection
make docstring-coverage  # interrogate (≥80% threshold)
make security            # Ruff security checks (S rules)
make quality             # All checks: lint + type-check + dead-code + docstring-coverage
make pre-commit          # Run all pre-commit hooks manually
```

**Legacy tools (kept for compatibility):**
```bash
make format-legacy       # black + isort (OLD)
make lint-legacy         # flake8 + black --check (OLD)
```

**Docker:**
```bash
make docker-up           # Start all services
make docker-down         # Stop (keep data)
make docker-rebuild      # Rebuild and restart
make docker-logs         # View logs
make docker-clean        # Remove containers and volumes
make docker-ps           # Show running containers
```

**Database:**
```bash
make migrate                           # Apply migrations
make migrate-create msg="description"  # Create new migration
make migrate-down                      # Rollback last migration
make migrate-history                   # Show migration history
make db-shell                          # Open psql shell
make db-reset                          # DANGEROUS: drop + recreate database
```

**Run Services (non-Docker):**
```bash
make run-api             # FastAPI server (localhost:8000)
make run-bot             # Telegram bot
make run-scraper         # Scraper worker (APScheduler)
make run-scrape-once     # Manual scrape test
```

**Utilities:**
```bash
make clean               # Remove build artifacts
make clean-all           # Clean + remove venv
make update-deps         # Show outdated packages
make update-deps-force   # Update all packages (careful!)
```

See `Makefile` for full list of 40+ commands.

## Architecture Overview

### Multi-Service Design

Lugar runs as **3 independent services** that communicate via PostgreSQL:

```
┌─────────────────────────────────────────────────────────┐
│                   PostgreSQL Database                    │
│  (Listings, ScrapingRuns, UserPreferences, Favorites)  │
└────────────────────┬────────────────────────────────────┘
         ▲                    ▲                    ▲
         │                    │                    │
    ┌────┴─────┐    ┌────────┴────────┐    ┌─────┴──────┐
    │ Telegram │    │   Scraper       │    │    API     │
    │   Bot    │    │   Worker        │    │  (Future)  │
    │          │    │  APScheduler    │    │  FastAPI   │
    └──────────┘    └─────────────────┘    └────────────┘
```

**Service 1: Scraper Worker** (`src/scheduler.py`)
- APScheduler runs scraping jobs every 15 minutes
- Fetches new listings from Idealista/Fotocasa
- Deduplicates and stores in database
- Triggers AI filtering for new listings

**Service 2: Telegram Bot** (`src/telegram/bot.py`)
- python-telegram-bot long-polling
- Listens for commands (`/status`, `/pause`, etc.)
- Sends notifications when new high-scoring listings found
- Reads from database to show listing history

**Service 3: API** (`src/main.py` - Future/Optional)
- FastAPI REST API for web dashboard
- Not required for MVP (Telegram-only)

### Data Flow

```
Every 15 minutes:
1. APScheduler → ScraperManager.run_all()
2. For each enabled scraper:
   - httpx.get(url) → fetch HTML
   - BeautifulSoup.parse() → extract listing data
   - Check if listing.external_id exists in DB (deduplication)
   - If new → INSERT into listings table
3. For each new listing:
   - FilterAgent.score(listing, criteria) → 0-100 (Claude Haiku API)
   - If score ≥ 70 → TelegramNotifier.send(listing, score)
4. Telegram bot sends rich message to group chat
```

### Key Abstractions

**BaseScraper Pattern (to be implemented):**
```python
from abc import ABC, abstractmethod

class BaseScraper(ABC):
    SOURCE_NAME: str

    @abstractmethod
    async def scrape(self) -> List[Listing]:
        """Fetch and parse listings from source."""

    async def _fetch(self, url: str) -> str:
        """Fetch HTML with rate limiting."""

    async def _parse(self, html: str) -> List[Listing]:
        """Parse HTML to Listing objects."""
```

**Database Models (to be in src/database.py):**
- `Listing` - Apartment data (price, size, location, features, ai_score, created_at)
- `ScrapingRun` - Job history (source, timestamp, listings_found, errors)
- `UserPreference` - Search criteria (future: multi-user)
- `Favorite` - User-marked favorites

**AI Agents (to be implemented):**
- `FilterAgent` - Score listings 0-100 based on criteria
- `AnalyzerAgent` - Detect red flags, fair pricing (future)
- `ChatAgent` - Answer user questions (future)

## Configuration System

### Environment Variables (.env)

Create from template: `cp .env.example .env`

**Critical settings:**
```bash
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/lugar

# Telegram Bot
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_CHAT_ID=-1001234567890

# AI
ANTHROPIC_API_KEY=sk-ant-api03-...
AI_MODEL=claude-3-haiku-20240307  # haiku (cheapest) | sonnet | opus
AI_MATCH_THRESHOLD=70             # 0-100 score threshold for notifications

# Scraper
SCRAPE_INTERVAL_MINUTES=15        # How often to scrape
SCRAPE_PAGES_PER_SOURCE=3         # Pagination limit
SCRAPE_DELAY_SECONDS=2            # Polite rate limiting
```

See `.env.example` for 150+ lines of configuration options.

### config/preferences.json

User search criteria with natural language support:

```json
{
  "criteria": {
    "price": {"min": 800, "max": 1400},
    "size": {"min": 50, "max": 80},
    "bedrooms": {"min": 1, "max": 2},
    "neighborhoods": ["Eixample", "Gràcia", "Sant Antoni"],
    "exclude_neighborhoods": ["Raval"],
    "must_have": ["elevator"],
    "nice_to_have": ["balcony", "air_conditioning"],
    "deal_breakers": ["ground_floor", "studio"]
  },
  "ai_preferences": {
    "location": "Quiet street away from nightlife but close to metro...",
    "building": "Well-maintained building with good insulation...",
    "neighborhood": "Safe residential area with cafes and parks...",
    "apartment_condition": "Move-in ready, clean, modern appliances...",
    "deal_breakers": "No apartments on very noisy streets..."
  },
  "scoring_weights": {
    "location": 0.30,
    "price_value": 0.25,
    "condition": 0.20,
    "features": 0.15,
    "neighborhood": 0.10
  },
  "notification_preferences": {
    "min_score_to_notify": 70,
    "max_notifications_per_day": 20,
    "notify_immediately": true
  }
}
```

### config/scrapers.json

Source-specific configuration with CSS selectors:

```json
{
  "sources": [
    {
      "name": "idealista",
      "enabled": true,
      "priority": 1,
      "config": {
        "base_url": "https://www.idealista.com",
        "search_path": "/alquiler-viviendas/barcelona-barcelona/",
        "selectors": {
          "listing_container": "article.item",
          "title": ".item-link",
          "price": ".item-price",
          "details": ".item-detail",
          "url": ".item-link[href]",
          "photo": ".item-multimedia img[src]"
        }
      },
      "rate_limiting": {
        "requests_per_minute": 20,
        "delay_between_requests": 3
      }
    }
  ]
}
```

## Pre-commit Hooks (RECENTLY OPTIMIZED)

### Performance Strategy

Pre-commit hooks use a **2-tier performance strategy**:

**Pre-commit (Fast - ~2.3s):**
- File checks (trailing whitespace, EOF, YAML/JSON/TOML validation)
- Ruff linting + formatting (10-100x faster than Black+Flake8)
- GitLeaks secret scanning (CRITICAL - always runs)
- Custom validators (file size 300 lines, organization, naming)

**Pre-push (Thorough - ~5-8s):**
- mypy type checking (~3-5s) - slowest check
- pydocstyle + interrogate (docstring validation)
- Vulture (dead code detection)
- Markdown/YAML/Dockerfile linting
- Alembic migration checks

### Key Settings

```yaml
fail_fast: true  # Stop on first error (faster feedback)
exclude: .vscode/, .trees/  # Skip irrelevant directories
```

### Performance Results

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| **Commit time** | ~10-12s | **~2.3s** | **5x faster** (78% reduction) |
| **Push time** | N/A | ~5-8s | All thorough checks |

### Usage

```bash
# Fast commits (automatic - 2.3s)
git commit -m "feat: add new feature"

# Thorough checks (automatic on push - 8s)
git push

# Manual thorough check
pre-commit run --hook-stage pre-push --all-files

# Install both hooks (done by make dev-install)
pre-commit install
pre-commit install --hook-type pre-push
```

### Custom Validation Scripts

Located in `scripts/`:

1. **check_file_size.py** - Enforces 300-line limit (50 for `__init__.py`, 600 for tests)
2. **check_file_organization.py** - Ensures files in correct directories
3. **check_file_naming.py** - Enforces snake_case naming convention

## Code Standards

### File Organization (Enforced by Pre-commit)

```
src/
├── scrapers/          # Scraper implementations (*_scraper.py or source name)
├── ai/                # AI agents (*Agent.py pattern)
├── telegram/          # Telegram bot components
├── database.py        # SQLAlchemy models
├── config.py          # Pydantic Settings
└── main.py            # FastAPI app
```

**Rules enforced:**
- All files ≤300 lines (src/**/*.py)
- `__init__.py` ≤50 lines (imports only)
- Test files ≤600 lines (tests/**/*.py)
- snake_case naming (no uppercase, hyphens, spaces)
- No Python code in config/ (JSON/YAML/TOML only)
- Test files must match `test_*.py`

### Coding Conventions

**Type hints required:**
```python
def fetch_listings(url: str, max_pages: int = 3) -> List[Listing]:
    """Fetch listings from URL."""
    pass
```

**Google-style docstrings required (≥80% coverage):**
```python
def parse_price(price_str: str) -> int:
    """Extract numeric price from string.

    Args:
        price_str: Price string like "1.200 €/mes"

    Returns:
        Price as integer (1200)

    Raises:
        ValueError: If price cannot be parsed
    """
    pass
```

**Async/await pattern:**
```python
async def scrape(self) -> List[Listing]:
    """Fetch and parse listings asynchronously."""
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(url)
        return await self._parse(response.text)
```

**Logging with structlog:**
```python
import structlog
logger = structlog.get_logger()

logger.info("scraper.started", source="idealista", pages=3)
logger.error("scraper.failed", source="idealista", error=str(e))
```

### Ruff Configuration (Modern Stack)

**Enabled rule sets (pyproject.toml):**
- E/W (pycodestyle)
- F (Pyflakes)
- I (isort - import sorting)
- C90 (McCabe complexity ≤10)
- N (pep8-naming)
- UP (pyupgrade)
- ASYNC (flake8-async)
- S (bandit security)
- B (bugbear)
- And 13 more...

**Per-file ignores:**
```toml
"__init__.py" = ["F401"]  # Unused imports OK
"tests/**/*.py" = ["S101", "PLR2004", "PT003", "N806"]  # Allow assert, magic values
"scripts/**/*.py" = ["T201", "PLR2004", "C901"]  # Allow print(), complexity
```

### mypy Configuration

```toml
[tool.mypy]
python_version = "3.11"
disallow_untyped_defs = true        # Strict typing
disallow_incomplete_defs = true
check_untyped_defs = true
warn_unused_ignores = true
strict_equality = true
show_error_codes = true

[[tool.mypy.overrides]]
module = ["anthropic.*", "openai.*", "telegram.*"]
ignore_missing_imports = true
```

## Docker Setup

### Services

```yaml
postgres (health_check)
  ↓
  ├→ api (FastAPI) [port 8000, profile: api]
  ├→ telegram-bot (long-polling)
  └→ scraper-worker (APScheduler)

redis (optional, profile: production)
pgadmin (optional, port 5050, profile: dev-tools)
migrate (one-time, profile: migrate)
```

### Profiles

```bash
# Core services (postgres, telegram, scraper)
docker-compose up -d

# With API server
docker-compose --profile api up -d

# With dev tools (PgAdmin on :5050)
docker-compose --profile dev-tools up -d

# Run migrations
docker-compose --profile migrate up

# Production (all services)
docker-compose --profile production up -d
```

### Common Commands

```bash
# View logs
docker-compose logs -f telegram-bot

# Execute in container
docker-compose exec scraper-worker python -m pytest

# Rebuild after code changes
docker-compose up -d --build

# Clean up
docker-compose down -v  # Remove volumes
```

## Testing Infrastructure

### Test Fixtures (tests/conftest.py)

**Fully configured and ready to use:**

**Database:**
- `db_engine` - In-memory SQLite (sync)
- `db_session` - Sync session
- `async_db_engine` - Async SQLite
- `async_db_session` - Async session

**Mocks:**
- `mock_anthropic_response` - Claude API
- `mock_openai_response` - GPT API
- `mock_ai_client` - Async mock
- `mock_telegram_bot` - Bot instance
- `mock_telegram_update` - Update object
- `mock_rate_limiter` - aiolimiter mock

**Test Data:**
- `sample_listing_data` - Realistic apartment
- `sample_user_preferences` - Search criteria
- `mock_idealista_html` - HTML response
- `mock_fotocasa_html` - HTML response

**API:**
- `api_client` - AsyncClient for FastAPI

### Test Markers

```python
@pytest.mark.unit          # Fast unit tests
@pytest.mark.integration   # Slower integration tests
@pytest.mark.scraper       # Scraper-specific tests
@pytest.mark.ai            # AI agent tests
@pytest.mark.telegram      # Telegram bot tests
@pytest.mark.slow          # Very slow tests
```

### Running Tests

```bash
# All tests
pytest
make test

# With coverage (HTML report at htmlcov/index.html)
make test-cov

# Specific markers
pytest -m unit
pytest -m "not slow"

# Specific file/test
pytest tests/test_scrapers.py
pytest tests/test_scrapers.py::test_price_parsing -v

# Watch mode
make test-watch

# With print output
pytest -v -s
```

### Coverage Goals

- Target: ≥80% code coverage
- Excluded: tests/, migrations/, __pycache__
- HTML report: `make test-cov` → `htmlcov/index.html`
- CI enforces coverage threshold

## Implementation Guide

### Starting MVP Development

**Critical path (to begin implementation):**

1. **src/database.py** - SQLAlchemy models
   ```python
   from sqlalchemy import Column, Integer, String, Float, DateTime, JSON
   from sqlalchemy.ext.asyncio import AsyncAttrs
   from sqlalchemy.orm import DeclarativeBase

   class Base(AsyncAttrs, DeclarativeBase):
       pass

   class Listing(Base):
       __tablename__ = "listings"
       id = Column(Integer, primary_key=True)
       external_id = Column(String, unique=True, index=True)
       title = Column(String)
       price = Column(Float)
       size = Column(Float)
       bedrooms = Column(Integer)
       # ... see docs/02-architecture/04-database-schema.md
   ```

2. **src/config.py** - Pydantic Settings
   ```python
   from pydantic_settings import BaseSettings

   class Settings(BaseSettings):
       DATABASE_URL: str
       TELEGRAM_BOT_TOKEN: str
       ANTHROPIC_API_KEY: str
       # ... load from .env

       class Config:
           env_file = ".env"
   ```

3. **src/scrapers/base.py** - Abstract scraper
4. **src/scrapers/idealista.py** - First scraper
5. **src/scrapers/manager.py** - Orchestration
6. **src/ai/base.py** - Abstract AI agent
7. **src/ai/filter.py** - AI filtering
8. **src/telegram/bot.py** - Telegram integration
9. **src/scheduler.py** - APScheduler main loop
10. **Database migrations** - Create initial schema

### Best Practices

**Before starting implementation:**
1. Read `docs/02-architecture/` - System design
2. Read `docs/04-development/` - Development guides
3. Set up environment: `make dev-install`
4. Create database models first
5. Write tests with provided fixtures

**Development workflow:**
1. Create feature branch
2. Implement with type hints + docstrings
3. Write tests (use conftest.py fixtures)
4. Run `make quality` (lint, type-check, dead-code, docstring-coverage)
5. Commit (pre-commit hooks run automatically <2s)
6. Push (pre-push hooks run automatically ~8s)

**Async pattern:**
```python
# For I/O-bound operations (scraping, database, AI)
async def fetch_listings(self) -> List[Listing]:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(url)
        return await self._parse(response.text)

# For database (async SQLAlchemy)
async def save_listing(self, listing: Listing):
    async with async_session() as session:
        session.add(listing)
        await session.commit()
```

## Important Notes

### Current Implementation Status

**✅ Complete:**
- All documentation (33 markdown files)
- Configuration system (.env, JSON configs)
- Docker multi-service architecture
- Dependency management (65+ packages)
- Pre-commit hooks (optimized 2-tier system)
- Testing infrastructure (fixtures, markers, mocks)
- Database migration framework (Alembic)
- Development tooling (Makefile, scripts)

**🔴 Not Implemented (waiting for first implementation):**
- All Python source code in src/ (only `__init__.py` stubs)
- Database models (src/database.py)
- Scrapers (src/scrapers/)
- AI agents (src/ai/)
- Telegram bot (src/telegram/)
- Database migrations (migrations/versions/)

### Key Design Decisions

1. **Multi-service architecture** - Three independent services (scraper, bot, API) communicate via PostgreSQL
2. **Async-first** - httpx (not requests), async SQLAlchemy, aiolimiter for rate limiting
3. **Database-centric** - PostgreSQL as single source of truth (no in-memory state)
4. **AI cost optimization** - Claude Haiku (~$0.0005/listing) with optional Sonnet upgrade
5. **Rate limiting** - Polite scraping with aiolimiter (20 req/min Idealista, 15 req/min Fotocasa)
6. **Notification threshold** - Configurable score (default 70/100)
7. **Testing with SQLite** - In-memory for speed, PostgreSQL for production
8. **Docker for development** - Multi-stage Dockerfile with profiles
9. **Pre-commit hooks split** - Fast checks on commit (<2s), slow checks on push (~8s)
10. **Configuration over convention** - JSON configs for scrapers/preferences, not hardcoded

### Ethical Scraping

- Respect robots.txt
- Use polite rate limiting (2-5 second delays)
- Rotate user agents
- Don't overwhelm servers
- Cache responses during development

### AI Cost Management

- Use Claude Haiku for filtering (cheapest)
- Batch requests where possible
- Cache AI responses
- Monitor usage via logs
- Set budget alerts

### Privacy & Security

- Never commit `.env` file
- Keep API keys secret
- Telegram bot token is sensitive
- Don't expose database publicly
- Use environment variables for all secrets
- GitLeaks scans on every commit (pre-commit hook)

---

**Last Updated:** 2025-01-26
**Current Phase:** Infrastructure Complete, Core Implementation Starting
**Pre-commit Performance:** Optimized to ~2.3s (5x faster than before)
