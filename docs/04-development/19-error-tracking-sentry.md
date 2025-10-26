# Sentry Error Tracking Guide

**Last Updated**: 2025-10-26

---

## Configuration

```bash
# .env
SENTRY_DSN=your_sentry_dsn_here
SENTRY_ENVIRONMENT=production
SENTRY_TRACES_SAMPLE_RATE=0.1
```

---

## Initialization

**Automatic** on app startup:

```python
from src.sentry_config import init_sentry

init_sentry()  # Called in src/main.py
```

---

## Capturing Errors

### Automatic (ERROR+ logs)

All logs at ERROR level or above are automatically sent to Sentry:

```python
logger.error("database_failed", error=str(e))
# Automatically sent to Sentry
```

### Manual Capture

```python
from src.sentry_config import capture_scraping_error

try:
    scrape_page()
except Exception as e:
    capture_scraping_error(
        source="idealista",
        error=e,
        url=url,
        page_number=1
    )
```

---

## Breadcrumbs

```python
from src.sentry_config import add_breadcrumb

add_breadcrumb("scraper", "Starting scrape", {"page": 1})
# Shows in Sentry error context
```

---

## Related Documentation

- [Structured Logging](11-structured-logging.md)
- [Error Handling](17-ai-error-handling.md)
