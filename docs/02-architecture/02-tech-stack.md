# Tech Stack

Detailed breakdown of technologies used in Lugar and the rationale behind each choice.

## Overview

Lugar uses a Python-centric stack optimized for:

- **Scraping** (Python ecosystem is best for web scraping)
- **AI Integration** (Python has best AI library support)
- **Cost Efficiency** (free tiers, minimal infrastructure)
- **Developer Experience** (type safety, hot reload, good tooling)

---

## Backend

### Python 3.11+

**Purpose**: Core application language

**Why Python**:

- Best ecosystem for web scraping (BeautifulSoup, Playwright, Scrapy)
- Excellent AI/ML library support (Anthropic, OpenAI SDKs)
- Rich data processing libraries (pandas, SQLAlchemy)
- Rapid development for MVPs
- Strong async support (asyncio)

**Alternatives Considered**:

- Node.js: Good for web, but weaker scraping libraries
- Go: Fast but overkill for MVP, smaller AI ecosystem
- Ruby: Good scraping, but dying ecosystem

**Version Choice**: 3.11+ for performance improvements and better type hints

---

### FastAPI

**Purpose**: Web framework for API endpoints

**Why FastAPI**:

- Extremely fast (Starlette + Pydantic)
- Automatic OpenAPI documentation
- Type hints throughout (better IDE support)
- Async support built-in
- Modern Python (no legacy baggage)
- Easy to extend

**Alternatives Considered**:

- Flask: Simpler but lacks async, type safety
- Django: Too heavy for our needs, REST not built-in
- Tornado: Good async but less modern

**Note**: FastAPI is optional for MVP (only needed if building web dashboard). Scraper + Bot can run standalone.

---

### SQLAlchemy 2.0

**Purpose**: Database ORM

**Why SQLAlchemy**:

- Industry standard for Python ORMs
- Supports both ORM and raw SQL
- Good migration story (Alembic)
- Type-safe with modern Python
- Excellent PostgreSQL support
- Connection pooling built-in

**Alternatives Considered**:

- Django ORM: Tied to Django framework
- Peewee: Simpler but less powerful
- Raw SQL: More control but more boilerplate

---

## Database

### PostgreSQL 14+

**Purpose**: Primary data store

**Why PostgreSQL**:

- **JSON Support**: Store features, AI responses as JSON
- **Full-text Search**: Search listing descriptions
- **Reliability**: ACID compliance, mature
- **Indexes**: Fast queries on price, neighborhood, etc.
- **Free Tier**: Available on Railway, Render, Heroku
- **GIS Support**: PostGIS for location queries (future)

**Schema Highlights**:

- Listings table with rich JSON fields
- Indexes on frequently queried fields
- Full history tracking (created_at, updated_at)

**Alternatives Considered**:

- SQLite: Too simple, no concurrent writes
- MySQL: Less JSON support, worse full-text search
- MongoDB: Overkill, prefer relational for this use case

---

### Redis (Optional)

**Purpose**: Caching and job queue

**Why Redis**:

- **Fast**: In-memory, microsecond latency
- **Simple**: Easy key-value operations
- **Job Queue**: BullMQ for background jobs
- **Free Tier**: Redis Labs, Upstash

**Used For**:

- Cache listing details (avoid re-scraping)
- Cache AI responses (save API costs)
- Job queue for scraping tasks
- Rate limiting data

**MVP Note**: Redis optional for MVP. Can use:

- APScheduler for scheduling (no separate queue)
- In-memory dicts for simple caching
- Add Redis later for production scalability

---

## Scraping

### httpx + BeautifulSoup4

**Purpose**: HTTP client and HTML parsing

**Why This Combo**:

- **httpx**: Modern async HTTP client, successor to Requests
- **BeautifulSoup**: Easy HTML parsing with CSS selectors
- **Async Support**: Full asyncio compatibility
- **HTTP/2**: Better performance
- **Lightweight**: No browser overhead

**Why httpx over Requests**:

- Native async/await support
- HTTP/2 and HTTP/1.1 support
- Better timeout handling
- Modern API, actively maintained
- Drop-in replacement for requests

**When to Use**:

- Static HTML sites (Idealista, Fotocasa in production)
- Sites that don't require JavaScript rendering
- Fast, async scraping

**Anti-Bot Note**: Target sites (Idealista, Fotocasa) have enterprise-grade anti-bot protection (DataDome, Geetest). Use httpx + BeautifulSoup with rate limiting and user agent rotation.

---

### Playwright (Testing Only)

**Purpose**: Browser automation for test fixture creation

**Why Playwright**:

- **JavaScript Support**: Renders JS-heavy sites
- **Headless**: Runs without UI
- **Cross-browser**: Chrome, Firefox, Safari
- **Python API**: Official Python bindings

**When to Use**:

- **One-time** test fixture creation (via browser DevTools)
- Recording VCR.py cassettes (initial run only)
- **Not for production scraping** (detected by anti-bot systems)

**Note**: Heavier than httpx + BS4. Use only for test setup, not production.

---

### fake-useragent

**Purpose**: Rotate user agents to avoid detection

**Why**:

- Avoids basic bot detection
- Randomizes user agent strings
- Updated regularly

---

## AI / LLMs

### Anthropic Claude

**Purpose**: AI filtering and analysis

**Why Claude**:

- **Quality**: Excellent at nuanced reasoning
- **Context**: Long context windows (100K+ tokens)
- **Cost**: Haiku tier is very cheap ($0.25/MTok)
- **Safety**: Less likely to produce harmful content
- **API**: Simple, well-documented

**Model Tiers**:

- **Haiku**: MVP choice ($0.25/$1.25 per MTok in/out)
- **Sonnet**: Better quality if needed ($3/$15 per MTok)
- **Opus**: Best quality, expensive ($15/$75 per MTok)

**Typical Usage**:

- 500-1000 tokens per listing analysis
- ~$0.001-0.002 per listing with Haiku
- 100 listings/day = $0.10-0.20/day = $3-6/month

**Alternatives Considered**:

- **OpenAI GPT-4**: More expensive, similar quality
- **GPT-3.5**: Cheaper but lower quality
- **Local LLMs**: Free but require GPU, slower

---

## Notifications

### python-telegram-bot

**Purpose**: Telegram Bot API client

**Why Telegram**:

- **Free**: No cost, no limits
- **Rich Media**: Photos, buttons, formatting
- **Group Chat**: Both users see messages
- **Mobile + Desktop**: Works everywhere
- **No Phone Number**: Can use without revealing number
- **API**: Well-documented, easy to use

**Why Not Email**:

- Slower delivery
- Less rich formatting
- Poor mobile experience
- Requires email server setup

**Why Not SMS**:

- Costs money ($0.01-0.10 per message)
- No photos or buttons
- Character limits

**Why Not WhatsApp**:

- Unofficial APIs (against TOS)
- Can get banned
- More complex setup

---

## Scheduling

### APScheduler

**Purpose**: Schedule scraping jobs

**Why APScheduler**:

- **Simple**: Works without separate queue service
- **Lightweight**: No Redis/RabbitMQ needed for MVP
- **Flexible**: Cron, interval, one-time jobs
- **Pythonic**: Easy to configure

**Alternatives Considered**:

- **Celery**: More powerful but requires message broker
- **Cron**: OS-level, harder to manage from Python
- **BullMQ**: Better but requires Redis

**Production Migration**:
When scaling beyond MVP, migrate to Celery + Redis for:

- Distributed workers
- Better failure handling
- Monitoring and observability

---

## Development Tools

### Alembic

**Purpose**: Database migrations

**Why Alembic**:

- **SQLAlchemy Integration**: Works seamlessly
- **Version Control**: Track schema changes
- **Up/Down Migrations**: Easy rollbacks
- **Auto-generation**: Creates migrations from models

---

### Pydantic

**Purpose**: Data validation and settings management

**Why Pydantic**:

- **Type Safety**: Runtime validation
- **FastAPI Integration**: Built-in
- **Settings**: Load and validate env vars
- **Serialization**: Easy JSON conversion

---

### pytest + Modern Testing Stack

**Purpose**: Comprehensive testing infrastructure

**Why pytest**:

- **Simple**: Minimal boilerplate
- **Powerful**: Fixtures, parametrization, markers
- **Async Support**: pytest-asyncio for async tests
- **Plugins**: Huge ecosystem
- **Industry Standard**: Most popular Python test framework

**Testing Dependencies**:

| Package | Purpose | Why |
|---------|---------|-----|
| **pytest-asyncio==0.23.4** | Async test support | Required for httpx, Telegram bot testing |
| **pytest-cov==4.1.0** | Coverage reporting | Track test coverage (>80% target) |
| **pytest-mock==3.12.0** | Mocking utilities | Simplified mocking interface |
| **pytest-timeout==2.2.0** | Test timeouts | Prevent hanging tests |
| **vcrpy==6.0.2** | HTTP recording | Record/replay HTTP for deterministic tests |
| **pytest-recording==0.13.2** | VCR.py integration | pytest markers for VCR.py |
| **respx==0.21.1** | httpx mocking | httpx-specific async mocking (unit tests) |
| **pytest-docker==2.0.0** | Docker fixtures | Integration tests with real PostgreSQL |
| **freezegun==1.4.0** | Time mocking | Test APScheduler without waiting |
| **factory-boy==3.3.0** | Test data factories | Generate realistic test data |
| **faker==22.0.0** | Fake data generation | Spanish locale support for realism |

**3-Layer Testing Strategy**:

1. **Unit Tests** (fast, <2s) - respx mocking, static fixtures
2. **Integration Tests** (medium, 5-10s) - VCR.py cassettes, real HTML
3. **E2E Tests** (slow, 30-60s) - Docker Compose, full pipeline

**Docker Test Profile**:

- In-memory PostgreSQL for speed (tmpfs)
- test-runner service with coverage reporting
- Isolated test network
- Run: `docker-compose --profile test up`

See [Testing Documentation](../04-development/04-testing.md) for complete guide.

---

### Ruff (Replaces Black + Flake8 + isort)

**Purpose**: Modern all-in-one linter and formatter

**Why Ruff**:

- **10-100x Faster**: Written in Rust
- **All-in-One**: Replaces Black, Flake8, isort, pyupgrade
- **Compatible**: Black-compatible formatting
- **Comprehensive**: 700+ lint rules
- **Fast Pre-commits**: ~1-2s for full codebase

**What Ruff Replaces**:

| Old Tool | Ruff Equivalent | Performance Gain |
|----------|----------------|------------------|
| Black | `ruff format` | 10-30x faster |
| Flake8 | `ruff check` | 10-100x faster |
| isort | `ruff check --select I` | 10-20x faster |
| pyupgrade | `ruff check --select UP` | Built-in |

**Pre-commit Performance** (with Ruff):

- **Before** (Black + Flake8 + isort): ~10-12s
- **After** (Ruff): ~2.3s
- **Improvement**: 5x faster (78% reduction)

**Configuration**: See `pyproject.toml` and `.pre-commit-config.yaml`

**Alternatives Considered**:

- **Black**: Slow, formatting only
- **Flake8**: Slow, linting only
- **Pylint**: Very slow, too opinionated
- **Ruff**: Fast, comprehensive, modern (✅ chosen)

---

### Docker

**Purpose**: Containerization

**Why Docker**:

- **Consistency**: Same env everywhere
- **Easy Setup**: `docker-compose up` and go
- **Production Ready**: Deploy anywhere
- **Isolation**: Clean dependencies

**docker-compose**:

- **Multi-service**: Database, app, bot all together
- **Development**: Quick local setup
- **CI/CD**: Easy to test and deploy

---

## Infrastructure & Deployment

### Railway / Render

**Purpose**: Cloud hosting

**Why These Platforms**:

- **Free Tier**: Good for MVP
- **PostgreSQL Included**: Managed database
- **Easy Deploy**: Git push to deploy
- **Environment Variables**: Built-in secrets management
- **Automatic HTTPS**: SSL certificates included

**Comparison**:

| Feature | Railway | Render |
|---------|---------|--------|
| Free Tier | $5/month credit | 750 hours/month |
| Database | Included | Included |
| Deploy Speed | Very fast | Fast |
| Interface | Modern, clean | More traditional |
| Logs | Good | Good |
| Scaling | Easy | Easy |

**Alternative**:

- **Local Only**: Run on Mac, no cloud costs

---

## Monitoring (Optional)

### Sentry

**Purpose**: Error tracking

**Why Sentry**:

- **Free Tier**: 5K events/month
- **Detailed Errors**: Stack traces, context
- **Alerts**: Telegram/email notifications
- **Source Maps**: Link to exact code line

**MVP Note**: Optional. Can add later when stable.

---

### structlog

**Purpose**: Structured logging

**Why structlog**:

- **JSON Logs**: Easy to parse and query
- **Context**: Add metadata to log entries
- **Performance**: Fast, async-friendly

**Example Log**:

```json
{
  "timestamp": "2025-10-25T10:30:00Z",
  "level": "INFO",
  "component": "scraper",
  "source": "idealista",
  "event": "new_listing",
  "listing_id": 12345,
  "price": 1200
}
```

---

## Cost Breakdown

### MVP (Local Deployment)

| Service | Cost |
|---------|------|
| Database (PostgreSQL local) | $0 |
| Scraping | $0 |
| Telegram | $0 |
| AI (Claude Haiku) | $5-15/month |
| **Total** | **$5-15/month** |

### Production (Cloud Deployment)

| Service | Cost |
|---------|------|
| Railway/Render (free tier) | $0-5/month |
| PostgreSQL (included) | $0 |
| Redis (Upstash free) | $0 |
| AI (Claude Haiku) | $5-15/month |
| **Total** | **$5-20/month** |

---

## Technology Decisions Summary

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Language | Python 3.11+ | Best for scraping + AI |
| Web Framework | FastAPI | Fast, modern, type-safe |
| Database | PostgreSQL 14+ | JSON support, reliability |
| ORM | SQLAlchemy 2.0 | Industry standard |
| HTTP Client | httpx | Async, modern, HTTP/2 |
| HTML Parsing | BeautifulSoup4 | Simple, reliable |
| AI | Claude Haiku | Good quality, low cost |
| Notifications | Telegram | Free, rich features |
| Scheduling | APScheduler | Simple for MVP |
| Testing Framework | pytest | Industry standard |
| HTTP Mocking | VCR.py + respx | Deterministic, async |
| Test Infrastructure | Docker Compose | Real services, isolated |
| Linter/Formatter | Ruff | 10-100x faster than alternatives |
| Pre-commit Hooks | pre-commit + Ruff | 5x faster (2.3s vs 12s) |
| Deployment | Railway/Render | Easy, free tier |

---

## Future Tech Considerations

As Lugar grows beyond MVP, consider:

**Web Dashboard**:

- Next.js 14 (React + TypeScript)
- Tailwind CSS for styling
- shadcn/ui for components

**Real-time Updates**:

- WebSockets (FastAPI supports)
- Or Server-Sent Events (simpler)

**Mobile App**:

- React Native (reuse web logic)
- Or Flutter (native performance)

**Advanced AI**:

- Fine-tune models on Barcelona data
- RAG (Retrieval Augmented Generation) for neighborhood knowledge
- Computer vision for photo quality analysis

**Analytics**:

- Mixpanel or PostHog for product analytics
- Custom dashboards with Grafana

---

## Next Steps

- [Understand Data Flow](./03-data-flow.md)
- [Review Database Schema](./04-database-schema.md)
- [Start Development](../04-development/01-local-setup.md)

---

[← Back: System Overview](./01-system-overview.md) | [Up: Architecture](./README.md) | [Next: Data Flow →](./03-data-flow.md)
