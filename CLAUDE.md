# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Lugar** (Spanish for "place") is an AI-powered apartment finder designed to help find the perfect apartment in Barcelona.

### What Lugar Does

1. **Scrapes** multiple apartment listing sites (Idealista, Fotocasa, etc.)
2. **Filters** listings using AI that understands natural language criteria
3. **Analyzes** listings for red flags, fair pricing, and neighborhood insights
4. **Notifies** via Telegram instantly when matching apartments are found

### Primary Use Case

Personal tool for apartment hunting in Barcelona. Built for a couple (user + wife) to receive instant Telegram notifications when great apartments become available.

### Key Differentiators

- **AI-powered filtering:** Understands "must have balcony" or "prefer quiet streets"
- **Multi-source:** Aggregates listings from multiple sites
- **Instant notifications:** Telegram group chat for both partners
- **Smart deduplication:** Tracks listings across sites and time

## Tech Stack

### Core Technologies

**Backend:**
- Python 3.11+ (scraping, AI, Telegram bot)
- FastAPI (future REST API for web dashboard)
- SQLAlchemy + PostgreSQL (data persistence)
- APScheduler (job scheduling)

**AI:**
- Anthropic Claude API (Haiku tier for cost efficiency)
- OpenAI GPT (optional fallback)

**Scraping:**
- httpx (async HTTP client)
- BeautifulSoup4 (HTML parsing)
- Playwright (for JavaScript-rendered sites, optional)

**Notifications:**
- python-telegram-bot (Telegram integration)

**Deployment:**
- Docker + Docker Compose
- Railway.app / Render.com (free tier friendly)

### Future Technologies

**Web Dashboard (Planned):**
- Next.js 14 (App Router)
- TypeScript, Tailwind CSS
- shadcn/ui components
- Prisma ORM

## Project Structure

```
lugar/
├── src/                    # Source code
│   ├── scrapers/          # Web scraping modules (Idealista, Fotocasa, etc.)
│   ├── ai/                # AI agents (filter, analyze, chat)
│   ├── telegram/          # Telegram bot
│   ├── database.py        # SQLAlchemy models
│   ├── config.py          # Configuration management
│   └── main.py            # Application entry point
├── config/                # Configuration files
│   ├── preferences.json   # Search criteria
│   └── scrapers.json      # Scraper configuration
├── docs/                  # Comprehensive documentation
│   ├── PRD.md            # Product Requirements Document
│   ├── 01-getting-started/
│   ├── 02-architecture/
│   ├── 03-features/
│   ├── 04-development/
│   ├── 05-deployment/
│   ├── 06-api-reference/
│   └── 07-guides/
├── tests/                 # Test suite
├── migrations/            # Alembic database migrations
├── requirements.txt       # Python dependencies
├── docker-compose.yml     # Docker development setup
├── Dockerfile            # Production container
└── .env.example          # Environment variables template
```

## Development Commands

### Docker Development (Recommended)

```bash
# Start all core services (postgres, telegram-bot, scraper)
docker-compose up -d

# Start with API server
docker-compose --profile api up -d

# Run database migrations
docker-compose --profile migrate up

# Start with dev tools (PgAdmin on :5050)
docker-compose --profile dev-tools up -d

# View logs
docker-compose logs -f                    # All services
docker-compose logs -f telegram-bot       # Telegram bot only
docker-compose logs -f scraper-worker     # Scraper only

# Rebuild after code changes
docker-compose up -d --build

# Stop services
docker-compose down                       # Stop, keep data
docker-compose down -v                    # Stop, remove all data

# Execute commands in running container
docker-compose exec api python -m pytest
docker-compose exec telegram-bot python -m src.telegram.bot
```

### Manual Development

```bash
# One-time setup
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your credentials

# Database setup
createdb lugar
alembic upgrade head

# Run services manually (3 separate terminals)
python -m src.telegram.bot      # Terminal 1: Telegram bot
python -m src.scheduler         # Terminal 2: Scraper worker
uvicorn src.main:app --reload   # Terminal 3: API (optional)

# Testing
pytest                                    # All tests
pytest tests/test_scrapers.py            # Specific file
pytest -k test_price_parsing             # Specific test
pytest --cov=src --cov-report=html       # With coverage
pytest -v -s                             # Verbose with print output
```

### Database Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Create new migration after model changes
alembic revision --autogenerate -m "add listing photos field"

# Rollback last migration
alembic downgrade -1

# Show current migration version
alembic current

# Show migration history
alembic history
```

### Manual Scraping (Testing)

```bash
# Scrape Idealista manually
docker-compose exec scraper-worker python -c "
from src.scrapers.idealista import IdealistaScraper
import asyncio
asyncio.run(IdealistaScraper().scrape())
"

# Test AI filtering
docker-compose exec scraper-worker python -c "
from src.ai.filter import FilterAgent
agent = FilterAgent()
# ... test agent
"

# Check database contents
docker-compose exec postgres psql -U postgres lugar -c "SELECT COUNT(*) FROM listings;"
```

## Architecture Overview

### Multi-Service Design

Lugar runs as **3 independent services** that communicate via PostgreSQL:

1. **scraper-worker** (`src/scheduler.py`)
   - APScheduler runs scraping jobs every 15 minutes
   - Fetches new listings from Idealista/Fotocasa
   - Deduplicates and stores in database
   - Triggers AI filtering for new listings

2. **telegram-bot** (`src/telegram/bot.py`)
   - python-telegram-bot long-polling
   - Listens for commands (`/status`, `/pause`, etc.)
   - Sends notifications when new high-scoring listings found
   - Reads from database to show listing history

3. **api** (`src/main.py`) - Future/Optional
   - FastAPI REST API for web dashboard
   - Not required for MVP (Telegram-only)

### Data Flow

```
Every 15 minutes:
1. APScheduler → ScraperManager.run_all()
2. For each enabled scraper (Idealista, Fotocasa):
   - Fetch search results HTML
   - Parse listing cards → extract data
   - Check if listing.external_id exists in DB
   - If new → save to DB, mark for AI filtering
3. For each new listing:
   - FilterAgent.score(listing, criteria) → 0-100
   - If score ≥ 70 → TelegramNotifier.send(listing, score)
4. Telegram bot sends rich message to group chat
```

### Key Abstractions

**BaseScraper Pattern:**
```python
# All scrapers inherit from BaseScraper
class IdealistaScraper(BaseScraper):
    async def scrape(self) -> List[Listing]:
        # Implementation uses httpx + BeautifulSoup
        pass
```

**Database Models (SQLAlchemy):**
- `Listing` - Apartment data (price, size, location, features, ai_score)
- `ScrapingRun` - Job history (source, start_time, listings_found, errors)
- Future: `UserPreference` for multi-user support

**AI Integration:**
- Direct Anthropic API calls (no MCP in MVP)
- Claude Haiku for cost efficiency (~$0.0005 per listing)
- Prompt template: listing data + user criteria → score + reasoning

## Configuration

### Environment Variables (.env)

Required:
- `DATABASE_URL` - PostgreSQL connection string
- `TELEGRAM_BOT_TOKEN` - From @BotFather
- `TELEGRAM_CHAT_ID` - Group chat ID
- `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` - AI provider

Optional:
- `LOG_LEVEL` - Logging level (default: INFO)
- `SCRAPE_INTERVAL_MINUTES` - Scraping frequency (default: 30)
- `NOTIFICATION_THRESHOLD` - Min score for alerts (default: 70)

### Search Criteria (config/preferences.json)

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
    },
    "natural_language": [
      "Must have balcony or terrace",
      "Prefer quiet streets",
      "Close to metro stations"
    ]
  },
  "notification_threshold": 70
}
```

## Current Status

### Implemented (✅)

- [x] Project structure and setup files
- [x] Comprehensive documentation
- [x] Docker development environment
- [x] Database schema design
- [x] Configuration system (.env, JSON configs)

### In Progress (🚧)

- [ ] Idealista scraper implementation
- [ ] Fotocasa scraper implementation
- [ ] AI Filter agent
- [ ] Telegram bot core
- [ ] Database migrations
- [ ] Testing infrastructure

### Planned (📋)

- [ ] AI Analyzer agent
- [ ] Web dashboard (Next.js)
- [ ] Price prediction ML model
- [ ] Neighborhood intelligence
- [ ] Multi-user support

## Code Standards

### Python Style

- Follow PEP 8
- Use `black` for formatting
- Type hints on all functions
- Google-style docstrings
- Max line length: 100

### Commit Messages

Conventional commits:
```bash
feat(scraper): add Fotocasa scraper
fix(ai): handle missing description gracefully
docs: update installation instructions
test(scrapers): add integration tests
```

### Testing

- Write tests for all new features
- Maintain >80% code coverage
- Use pytest fixtures for common setup
- Mock external API calls in tests

## Key Files to Read

**For understanding the system:**
1. `docs/PRD.md` - Complete product requirements
2. `docs/02-architecture/01-system-overview.md` - Architecture
3. `docs/01-getting-started/01-quick-start.md` - Setup instructions

**For implementation:**
1. `src/main.py` - Application entry point
2. `src/scrapers/base.py` - Scraper interface
3. `src/database.py` - Data models
4. `config/preferences.json` - Search criteria format

**For extending:**
1. `docs/04-development/03-adding-scrapers.md` - Add listing sources
2. `docs/04-development/04-testing.md` - Testing guide
3. `docs/04-development/05-code-standards.md` - Code style

## Implementation Patterns

### Adding a New Scraper

1. **Create scraper class** in `src/scrapers/newsource.py`:
```python
from src.scrapers.base import BaseScraper

class NewSourceScraper(BaseScraper):
    SOURCE_NAME = "newsource"

    async def scrape(self) -> List[Listing]:
        # 1. Build search URL from preferences
        # 2. Fetch HTML with httpx
        # 3. Parse with BeautifulSoup
        # 4. Return List[Listing] objects
        pass
```

2. **Add to config** in `config/scrapers.json`:
```json
{
  "sources": [
    {"name": "newsource", "enabled": true, "priority": 3}
  ]
}
```

3. **Register** in `src/scrapers/manager.py`:
```python
SCRAPERS = {
    'idealista': IdealistaScraper,
    'newsource': NewSourceScraper,  # Add here
}
```

4. **Write tests** in `tests/test_scrapers.py`:
```python
@pytest.mark.asyncio
async def test_newsource_price_parsing():
    scraper = NewSourceScraper()
    assert scraper._parse_price("1.200€") == 1200
```

See: `docs/04-development/03-adding-scrapers.md` for full guide

### Adding a Telegram Command

1. **Define handler** in `src/telegram/commands.py`:
```python
async def handle_favorites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /favorites command"""
    # Query database for favorited listings
    # Format and send message
    pass
```

2. **Register** in `src/telegram/bot.py`:
```python
application.add_handler(CommandHandler("favorites", handle_favorites))
```

3. **Restart bot**:
```bash
docker-compose restart telegram-bot
```

### Modifying Search Criteria

**Option 1: Edit config file** (requires restart):
```bash
nano config/preferences.json
docker-compose restart scraper-worker
```

**Option 2: Via Telegram** (future feature):
```
/criteria price min 900 max 1500
```

## Deployment

**MVP Deployment (Recommended):**
- Docker Compose on local machine or VPS
- Railway.app or Render.com free tier
- PostgreSQL free tier (10GB)
- Claude Haiku API (~$5-10/month)

**Production Deployment:**
- Same as MVP but on paid tier if needed
- Add monitoring (Sentry)
- Set up database backups
- Configure alerts

See: `docs/05-deployment/`

## Resources

**Documentation:**
- Full docs in `docs/` directory
- PRD: `docs/PRD.md`
- Quick start: `docs/01-getting-started/01-quick-start.md`

**External APIs:**
- Anthropic Claude: https://docs.anthropic.com/
- Telegram Bot API: https://core.telegram.org/bots/api
- python-telegram-bot: https://docs.python-telegram-bot.org/

**Scraping:**
- BeautifulSoup: https://www.crummy.com/software/BeautifulSoup/
- httpx: https://www.python-httpx.org/

## Important Notes

### Ethical Scraping

- Respect robots.txt
- Use polite rate limiting (2-5 second delays)
- Don't overwhelm servers
- Cache responses during development
- Rotate user agents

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

## Getting Help

1. **Documentation:** Check `docs/` directory first
2. **Code Comments:** In-code documentation for complex logic
3. **Tests:** Tests show usage examples
4. **Logs:** Check `logs/` for debugging info

## Git Workflow

**Branches:**
- `main` - Stable, deployable code
- Feature branches: `feature/scraper-fotocasa`
- Fix branches: `fix/telegram-encoding`

**Before Committing:**
1. Run tests: `pytest`
2. Format code: `black src/ tests/`
3. Check types: `mypy src/`
4. Conventional commit message

**Deployment:**
- Push to `main` triggers deployment (if CI/CD set up)
- Manual deploy: See `docs/05-deployment/`

---

**Last Updated:** 2025-01-26
**Current Phase:** MVP Development
**Status:** Documentation Complete, Implementation Starting
