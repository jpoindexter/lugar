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

## Development Workflow

### Local Development

```bash
# Setup
cp .env.example .env
# Edit .env with your credentials

# Start with Docker
docker-compose up -d

# Or run directly
pip install -r requirements.txt
python -m src.main

# Run tests
pytest
```

### Key Commands

```bash
# Database migrations
alembic upgrade head
alembic revision --autogenerate -m "description"

# Manual scrape (testing)
python -c "from src.scrapers.idealista import IdealistaScraper; import asyncio; asyncio.run(IdealistaScraper().scrape())"

# Check logs
tail -f logs/lugar.log
tail -f logs/scrapers.log
```

### Testing

- Unit tests: `pytest tests/test_*.py`
- Integration tests: `pytest tests/integration/`
- Coverage: `pytest --cov=src tests/`

## Architecture

### Data Flow

```
1. Scheduler triggers scrape (every 30 min)
2. Scrapers fetch listings from sources
3. Save to PostgreSQL (deduplicating)
4. AI Filter agent scores each listing (0-100)
5. Listings scoring ≥70 trigger Telegram notification
6. Users can interact via Telegram commands
```

### Components

**Scrapers:**
- `BaseScraper` abstract class
- Concrete implementations: `IdealistaScraper`, `FotocasaScraper`
- `ScraperManager` orchestrates all scrapers

**AI Agents:**
- `FilterAgent` - Scores listings against criteria
- `AnalyzerAgent` - Deep analysis (red flags, price assessment)
- `ChatAgent` - Conversational interface (future)

**Telegram Bot:**
- Command handlers (`/start`, `/status`, `/pause`, etc.)
- Notification formatter (rich message formatting)
- Interactive buttons (favorite, hide, etc.)

**Database:**
- `Listing` model (apartments)
- `ScrapingRun` model (job history)
- `UserPreference` model (search criteria, future multi-user)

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

## Common Tasks

### Add a New Scraper

1. Create `src/scrapers/newsource.py` extending `BaseScraper`
2. Implement `scrape()` and `_parse_listing_card()` methods
3. Add configuration to `config/scrapers.json`
4. Register in `src/scrapers/manager.py`
5. Write tests in `tests/test_scrapers.py`

See: `docs/04-development/03-adding-scrapers.md`

### Modify Search Criteria

Edit `config/preferences.json` and restart application.

### Add a New Telegram Command

1. Create handler in `src/telegram/commands.py`
2. Register in `src/telegram/bot.py`
3. Add to command list in `/help` handler
4. Document in `docs/03-features/03-telegram-bot.md`

### Deploy Updates

```bash
git pull origin main
docker-compose up -d --build
docker-compose exec app alembic upgrade head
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
