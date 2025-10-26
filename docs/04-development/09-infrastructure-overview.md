# Infrastructure Overview

**Last Updated**: 2025-10-26
**Audience**: Developers
**Purpose**: Understand Lugar's infrastructure architecture and component responsibilities

---

## Table of Contents

1. [Introduction](#introduction)
2. [Infrastructure Components](#infrastructure-components)
3. [Component Responsibilities](#component-responsibilities)
4. [Dependency Map](#dependency-map)
5. [Quick Reference](#quick-reference)
6. [Component Details](#component-details)

---

## Introduction

Lugar's infrastructure is built on 7 core modules that handle all system-level concerns:

- **Database** - Data persistence and ORM
- **Configuration** - Settings and preferences management
- **Logging** - Structured logging and diagnostics
- **Error Tracking** - Sentry integration for production monitoring
- **Metrics** - Prometheus metrics for observability
- **Scheduler** - Background job execution
- **API Server** - REST API for web access

These modules are designed to be:
- **Independent**: Each module has a single responsibility
- **Reusable**: Can be imported and used throughout the codebase
- **Configurable**: Settings-driven behavior
- **Observable**: Built-in logging and metrics

---

## Infrastructure Components

### Core Infrastructure Modules

| Module | File | Lines | Purpose |
|--------|------|-------|---------|
| Database | `src/database.py` | 395 | SQLAlchemy models, connection pooling, sessions |
| Configuration | `src/config.py` | 421 | Settings management, validation, config loading |
| Logging | `src/logging_config.py` | 230 | Structured logging with structlog |
| Error Tracking | `src/sentry_config.py` | 295 | Sentry integration and error capture |
| Metrics | `src/metrics.py` | 296 | Prometheus metrics collection |
| Scheduler | `src/scheduler.py` | 172 | APScheduler for background jobs |
| API Server | `src/main.py` | 260 | FastAPI application with REST endpoints |

**Total Infrastructure Code**: ~2,069 lines

---

## Component Responsibilities

### 1. Database (`src/database.py`)

**Primary Responsibility**: Data persistence and ORM

**What it provides**:
- SQLAlchemy models (`Listing`, `ScrapingRun`, `Notification`)
- Database engine with connection pooling
- Session management with context managers
- Health check functionality
- Database initialization

**When to use**:
- Creating/querying listings
- Recording scraper runs
- Storing notifications
- Database migrations

**Example**:
```python
from src.database import get_db_session, Listing

with get_db_session() as session:
    listings = session.query(Listing).filter(Listing.ai_score >= 80).all()
```

---

### 2. Configuration (`src/config.py`)

**Primary Responsibility**: Settings and preferences management

**What it provides**:
- `Settings` class with 50+ environment variables
- `PreferencesConfig` for search criteria
- `ScrapersConfig` for scraper configuration
- Pydantic validation
- Hot-reload capability

**When to use**:
- Accessing any application setting
- Reading user preferences
- Checking scraper configuration
- Validating configuration

**Example**:
```python
from src.config import settings, preferences

print(f"AI Provider: {settings.AI_PROVIDER}")
print(f"Price range: €{preferences.price_min}-{preferences.price_max}")
```

---

### 3. Logging (`src/logging_config.py`)

**Primary Responsibility**: Structured logging and diagnostics

**What it provides**:
- Structured JSON logging (production)
- Colored console logging (development)
- Context managers for temporary context
- Domain-specific log functions
- Integration with Sentry

**When to use**:
- Logging any application event
- Adding context to logs
- Debugging issues
- Recording performance metrics

**Example**:
```python
from src.logging_config import get_logger, log_scraping_event

logger = get_logger(__name__)
logger.info("scraper_started", source="idealista", page=1)

log_scraping_event("page_fetched", source="idealista", duration=1.5)
```

---

### 4. Error Tracking (`src/sentry_config.py`)

**Primary Responsibility**: Production error monitoring

**What it provides**:
- Sentry SDK initialization
- Custom error capture helpers
- Breadcrumb tracking
- Transaction/span tracking
- User context management

**When to use**:
- Initializing Sentry on startup
- Capturing errors with context
- Adding breadcrumbs for debugging
- Tracking performance transactions

**Example**:
```python
from src.sentry_config import capture_scraping_error, add_breadcrumb

add_breadcrumb("scraper", "Starting Idealista scrape", {"page": 1})

try:
    scrape_page()
except Exception as e:
    capture_scraping_error(
        source="idealista",
        error=e,
        url="https://idealista.com/...",
        page_number=1
    )
```

---

### 5. Metrics (`src/metrics.py`)

**Primary Responsibility**: Prometheus metrics collection

**What it provides**:
- 30+ Prometheus metrics
- Recording functions for common operations
- Counter, Gauge, Histogram metrics
- Label support for dimensions

**When to use**:
- Recording scraping performance
- Tracking AI usage and cost
- Monitoring notifications
- Database query metrics

**Example**:
```python
from src.metrics import record_scraping_run, record_ai_request

record_scraping_run(
    source="idealista",
    duration=45.2,
    success=True,
    listings_found=23,
    pages_scraped=3
)

record_ai_request(
    provider="lm_studio",
    model="Qwen2.5-14B",
    operation="filter",
    duration=0.58,
    tokens_in=150,
    tokens_out=75,
    cost=0.0
)
```

---

### 6. Scheduler (`src/scheduler.py`)

**Primary Responsibility**: Background job execution

**What it provides**:
- APScheduler integration
- Interval-based job scheduling
- Graceful shutdown handling
- Database health checks before jobs

**When to use**:
- Running periodic scraping jobs
- Scheduling any background task
- Starting the scraper worker

**Example**:
```python
from src.scheduler import ScraperScheduler

scheduler = ScraperScheduler()
scheduler.start()  # Runs scraping every 30 minutes (configurable)
```

---

### 7. API Server (`src/main.py`)

**Primary Responsibility**: REST API for web access

**What it provides**:
- 7 FastAPI endpoints
- Health checks
- Configuration exposure
- Listing queries
- Statistics
- Prometheus metrics endpoint

**When to use**:
- Exposing data via REST API
- Web dashboard integration
- Monitoring system health
- Querying listings

**Example**:
```python
# Run the API server
# uvicorn src.main:app --reload

# Query endpoints:
# GET /health
# GET /listings?min_score=80&limit=20
# GET /stats
# GET /metrics
```

---

## Dependency Map

### Initialization Order

```
1. config.py          (no dependencies)
   ↓
2. logging_config.py  (depends on: config)
   ↓
3. database.py        (depends on: config, logging)
   ↓
4. sentry_config.py   (depends on: config)
   ↓
5. metrics.py         (depends on: config)
   ↓
6. scheduler.py       (depends on: config, database, logging, metrics)
   ↓
7. main.py           (depends on: all of the above)
```

### Import Dependencies

```
config.py:
  - pydantic
  - pydantic_settings
  - json, pathlib

logging_config.py:
  - config (settings)
  - structlog

database.py:
  - config (settings)
  - logging_config (get_logger)
  - sqlalchemy

sentry_config.py:
  - config (settings)
  - sentry_sdk

metrics.py:
  - prometheus_client

scheduler.py:
  - config (settings)
  - database (health_check)
  - logging_config (get_logger)
  - apscheduler

main.py:
  - config (settings)
  - database (all models, sessions)
  - logging_config (get_logger)
  - sentry_config (init_sentry)
  - metrics (all recording functions)
  - fastapi
```

---

## Quick Reference

### "I need to..." Decision Tree

| Task | Module to Use | Function/Class |
|------|---------------|----------------|
| Access a setting | `config.py` | `settings.VARIABLE_NAME` |
| Get user preferences | `config.py` | `preferences.price_min`, etc. |
| Query database | `database.py` | `get_db_session()` |
| Create a listing | `database.py` | `Listing(...)` |
| Log an event | `logging_config.py` | `logger.info(...)` |
| Capture an error | `sentry_config.py` | `capture_scraping_error(...)` |
| Record a metric | `metrics.py` | `record_scraping_run(...)` |
| Schedule a job | `scheduler.py` | `ScraperScheduler()` |
| Add an API endpoint | `main.py` | `@app.get("/endpoint")` |

### File Edit Guide

| What are you changing? | Edit this file |
|-------------------------|----------------|
| Environment variables | `.env` |
| Search criteria | `config/preferences.json` |
| Scraper configuration | `config/scrapers.json` |
| Database models | `src/database.py` |
| Application settings | `src/config.py` |
| Log format/output | `src/logging_config.py` |
| Sentry configuration | `src/sentry_config.py` |
| Metrics definitions | `src/metrics.py` |
| Scraping schedule | `src/scheduler.py` |
| API endpoints | `src/main.py` |

---

## Component Details

### Database Connection Pooling

**Configuration** (in `src/database.py`):
```python
pool_size=10           # Persistent connections
max_overflow=20        # Additional connections under load
pool_pre_ping=True     # Health check before using connection
pool_recycle=3600      # Recycle connections every hour
```

**Total capacity**: 10 + 20 = 30 concurrent connections max

### Logging Modes

**Development** (`DEBUG=true`):
- Colored console output
- Human-readable format
- Extra debug information

**Production** (`DEBUG=false`):
- JSON-formatted logs
- Machine-parseable
- Sentry integration

### Metrics Architecture

**30+ metrics across 5 categories**:
1. Scraping metrics (runs, duration, errors, pages)
2. AI metrics (requests, tokens, cost, scores)
3. Notification metrics (sent, delivery, errors)
4. Listing metrics (active, favorited, by score)
5. System health metrics (uptime, cache hits)

**Exposure**: `GET /metrics` endpoint (Prometheus format)

### Scheduler Configuration

**Default interval**: 30 minutes (configurable via `SCRAPE_INTERVAL_MINUTES`)

**Graceful shutdown**: Handles SIGINT/SIGTERM signals

**Health checks**: Verifies database connectivity before running jobs

---

## Integration Patterns

### Starting a New Feature

1. **Configuration first**: Add settings to `config.py` if needed
2. **Database model**: Create/update models in `database.py`
3. **Implementation**: Write your feature code
4. **Logging**: Use `get_logger(__name__)`
5. **Error handling**: Use Sentry capture helpers
6. **Metrics**: Record relevant metrics
7. **API**: Expose via REST endpoint if needed

### Example: Adding a New Scraper

```python
# 1. Configuration (already exists in config/scrapers.json)

# 2. Implementation
from src.scrapers.base import BaseScraper
from src.logging_config import get_logger
from src.metrics import record_scraping_run
from src.sentry_config import capture_scraping_error

logger = get_logger(__name__)

class NewScraper(BaseScraper):
    SOURCE_NAME = "newsource"

    async def scrape(self):
        logger.info("scraper_started", source=self.SOURCE_NAME)

        try:
            # Scraping logic
            listings = await self._fetch_listings()

            record_scraping_run(
                source=self.SOURCE_NAME,
                duration=...,
                success=True,
                listings_found=len(listings)
            )

            return listings

        except Exception as e:
            capture_scraping_error(source=self.SOURCE_NAME, error=e)
            raise
```

---

## Testing Infrastructure Components

### Database Tests
```python
from src.database import get_db_session, Listing

def test_create_listing():
    with get_db_session() as session:
        listing = Listing(title="Test", price=1000, ...)
        session.add(listing)
        session.commit()
        assert listing.id is not None
```

### Configuration Tests
```python
from src.config import settings

def test_settings_validation():
    assert settings.AI_PROVIDER in ["lm_studio", "anthropic", "openai"]
    assert settings.LOG_LEVEL in ["DEBUG", "INFO", "WARNING", "ERROR"]
```

### Logging Tests
```python
from src.logging_config import get_logger

def test_structured_logging(caplog):
    logger = get_logger("test")
    logger.info("test_event", key="value")
    assert "test_event" in caplog.text
```

---

## Performance Considerations

### Database
- Connection pooling prevents connection exhaustion
- Indexes on frequently queried fields (ai_score, price, neighborhood)
- Pool pre-ping prevents stale connections

### Logging
- Asynchronous logging in production
- Log rotation to prevent disk fill
- Structured format for efficient parsing

### Metrics
- Metrics collection is low-overhead (~1ms per recording)
- Prometheus scraping happens on-demand
- Labels allow multi-dimensional analysis

### Scheduler
- Single-threaded execution prevents concurrent scraping conflicts
- Graceful shutdown prevents job interruption
- Database health checks prevent failures

---

## Troubleshooting

### Database Issues
```python
# Check health
from src.database import health_check
assert health_check()

# View connection pool stats
from src.database import get_engine
engine = get_engine()
print(engine.pool.status())
```

### Configuration Issues
```python
# Validate configuration
from src.config import get_config_summary
print(get_config_summary())

# Reload configuration (hot-reload)
from src.config import reload_config
reload_config()
```

### Logging Issues
```bash
# Check log files
tail -f logs/lugar.log

# Adjust log level
export LOG_LEVEL=DEBUG
```

### Metrics Issues
```bash
# Check metrics endpoint
curl http://localhost:8000/metrics

# View specific metric
curl http://localhost:8000/metrics | grep lugar_scraping_runs_total
```

---

## Related Documentation

- [Database Operations Guide](10-database-operations.md)
- [Structured Logging Guide](11-structured-logging.md)
- [Prometheus Metrics Guide](20-prometheus-metrics.md)
- [Error Tracking with Sentry](19-error-tracking-sentry.md)
- [Background Jobs Guide](21-background-jobs.md)
- [REST API Reference](../06-api-reference/01-rest-api.md)

---

**Next Steps**: Read [Database Operations Guide](10-database-operations.md) to learn how to use the database module.
