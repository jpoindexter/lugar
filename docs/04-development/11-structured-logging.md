# Structured Logging Guide

**Last Updated**: 2025-10-26
**Audience**: Developers
**Purpose**: Learn how to use Lugar's structured logging system

---

## Table of Contents

1. [Introduction](#introduction)
2. [Quick Start](#quick-start)
3. [Getting a Logger](#getting-a-logger)
4. [Log Levels](#log-levels)
5. [Structured Fields](#structured-fields)
6. [Domain-Specific Logging](#domain-specific-logging)
7. [Context Management](#context-management)
8. [Development vs Production](#development-vs-production)
9. [Integration with Sentry](#integration-with-sentry)
10. [Best Practices](#best-practices)
11. [Troubleshooting](#troubleshooting)

---

## Introduction

Lugar uses **structlog** for structured logging. This provides:

- **JSON-formatted logs** in production (machine-parseable)
- **Colored console output** in development (human-readable)
- **Consistent log format** across all modules
- **Contextual information** with every log entry
- **Integration with Sentry** for error tracking

**Location**: `src/logging_config.py` (230 lines)

---

## Quick Start

### Basic Logging

```python
from src.logging_config import get_logger

logger = get_logger(__name__)

# Simple log
logger.info("application_started")

# Log with context
logger.info("scraping_completed", source="idealista", listings_found=23)

# Error logging
try:
    result = risky_operation()
except Exception as e:
    logger.error("operation_failed", error=str(e), operation="risky_operation")
```

### Output Examples

**Development** (colored, human-readable):
```
2025-10-26T14:23:45.123456Z [info     ] application_started
2025-10-26T14:23:47.456789Z [info     ] scraping_completed    listings_found=23 source=idealista
2025-10-26T14:23:48.789012Z [error    ] operation_failed      error='Division by zero' operation=risky_operation
```

**Production** (JSON):
```json
{"event": "application_started", "level": "info", "timestamp": "2025-10-26T14:23:45.123456Z", "logger": "src.main"}
{"event": "scraping_completed", "level": "info", "timestamp": "2025-10-26T14:23:47.456789Z", "logger": "src.scrapers.idealista", "source": "idealista", "listings_found": 23}
{"event": "operation_failed", "level": "error", "timestamp": "2025-10-26T14:23:48.789012Z", "logger": "src.main", "error": "Division by zero", "operation": "risky_operation"}
```

---

## Getting a Logger

### Standard Usage

```python
from src.logging_config import get_logger

# Get logger for current module
logger = get_logger(__name__)

# Now you can log
logger.info("event_name", key1="value1", key2="value2")
```

### Module-Specific Loggers

```python
# In src/scrapers/idealista.py
from src.logging_config import get_logger

logger = get_logger(__name__)  # Logger name: "src.scrapers.idealista"

# In src/ai/filter.py
logger = get_logger(__name__)  # Logger name: "src.ai.filter"
```

**Why use `__name__`?**
- Automatically namespaces logs by module
- Easy to filter logs by component
- Shows where log originated

---

## Log Levels

### Available Levels

```python
from src.logging_config import DEBUG, INFO, WARNING, ERROR, CRITICAL

logger.debug("detailed_debug_info", variable=value)
logger.info("normal_operation", status="success")
logger.warning("potential_issue", metric=threshold)
logger.error("operation_failed", error=str(e))
logger.critical("system_failure", reason="database_down")
```

### Level Meanings

| Level | Constant | When to Use | Example |
|-------|----------|-------------|---------|
| DEBUG | `DEBUG` | Detailed diagnostic info | Variable values, function entry/exit |
| INFO | `INFO` | Normal operation events | Scraper started, listing saved |
| WARNING | `WARNING` | Unexpected but handled | Missing optional field, slow query |
| ERROR | `ERROR` | Operation failed | Scraping failed, API error |
| CRITICAL | `CRITICAL` | System-level failure | Database down, out of memory |

### Configuring Log Level

**Via environment variable** (`.env`):
```bash
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL
```

**At runtime**:
```python
import logging
logging.getLogger().setLevel(logging.DEBUG)
```

---

## Structured Fields

### Key-Value Logging

The power of structured logging is adding **context** to every log:

```python
logger = get_logger(__name__)

# Instead of:
logger.info("Scraped 23 listings from idealista")  # ❌ Hard to parse

# Do this:
logger.info("scraping_completed",  # ✅ Structured
    source="idealista",
    listings_found=23,
    pages_scraped=3,
    duration_seconds=45.2
)
```

### Automatic Fields

Every log entry automatically includes:

- **timestamp**: ISO 8601 format
- **level**: Log level (info, error, etc.)
- **logger**: Module name
- **event**: Event name (first argument)

### Custom Fields

Add any key-value pairs:

```python
logger.info("listing_processed",
    listing_id=123,
    source="idealista",
    price=1200,
    score=85,
    neighborhood="Eixample",
    bedrooms=2,
    features=["elevator", "balcony"],
    processing_time_ms=145.3
)
```

### Nested Data

```python
logger.info("api_request",
    endpoint="/listings",
    method="GET",
    params={"min_score": 80, "limit": 20},
    response_time_ms=234.5,
    status_code=200
)
```

---

## Domain-Specific Logging

Lugar provides helper functions for common logging patterns:

### Function Call Logging

```python
from src.logging_config import get_logger, log_function_call

logger = get_logger(__name__)

def process_listing(listing_id):
    log_function_call(logger, "process_listing", listing_id=listing_id)
    # ... function logic
```

Output:
```json
{"event": "function_called", "function": "process_listing", "listing_id": 123}
```

### Scraping Events

```python
from src.logging_config import get_logger, log_scraping_event

logger = get_logger(__name__)

# Log scraping started
log_scraping_event(logger, "started", source="idealista", page=1)

# Log scraping completed
log_scraping_event(logger, "completed", source="idealista",
    listings_found=23, duration=45.2)

# Log scraping failed
log_scraping_event(logger, "failed", source="idealista",
    error="Connection timeout")
```

Output:
```json
{"event": "scraping_started", "event_type": "scraping", "source": "idealista", "page": 1}
{"event": "scraping_completed", "event_type": "scraping", "source": "idealista", "listings_found": 23, "duration": 45.2}
{"event": "scraping_failed", "event_type": "scraping", "source": "idealista", "error": "Connection timeout"}
```

### AI Processing Events

```python
from src.logging_config import get_logger, log_ai_event

logger = get_logger(__name__)

# Log AI filtering
log_ai_event(logger, "filtering", listing_id=123,
    score=85, provider="lm_studio", tokens_used=150)

# Log AI analysis
log_ai_event(logger, "analyzing", listing_id=123,
    red_flags=["no_elevator"], pros=["balcony", "quiet"])
```

Output:
```json
{"event": "ai_filtering", "event_type": "ai", "listing_id": 123, "score": 85, "provider": "lm_studio", "tokens_used": 150}
```

### Notification Events

```python
from src.logging_config import get_logger, log_notification_event

logger = get_logger(__name__)

# Log notification sent
log_notification_event(logger, "sent", listing_id=123,
    chat_id=7592169050, delivery_time_ms=234)

# Log notification failed
log_notification_event(logger, "failed", listing_id=123,
    error="Rate limit exceeded")
```

### Performance Metrics

```python
from src.logging_config import get_logger, log_performance_metric
import time

logger = get_logger(__name__)

start = time.time()
# ... operation
duration = (time.time() - start) * 1000  # Convert to ms

log_performance_metric(logger, "database_query", duration_ms=duration,
    query_type="select", rows_returned=50)
```

Output:
```json
{"event": "performance_metric", "event_type": "performance", "operation": "database_query", "duration_ms": 45.3, "query_type": "select", "rows_returned": 50}
```

---

## Context Management

### Temporary Context with LogContext

Add context that applies to multiple log calls:

```python
from src.logging_config import get_logger, LogContext

logger = get_logger(__name__)

# Add context for a block of code
with LogContext(logger, request_id="abc123", user_id=42) as ctx_logger:
    ctx_logger.info("processing_started")
    # ... processing logic
    ctx_logger.info("processing_completed")
    # All logs include request_id and user_id
```

Output:
```json
{"event": "processing_started", "request_id": "abc123", "user_id": 42}
{"event": "processing_completed", "request_id": "abc123", "user_id": 42}
```

### Binding Permanent Context

```python
logger = get_logger(__name__)

# Create a logger with permanent context
scraper_logger = logger.bind(source="idealista", run_id="abc123")

# All logs from this logger include source and run_id
scraper_logger.info("page_fetched", page=1)
scraper_logger.info("page_fetched", page=2)
scraper_logger.info("scraping_completed", total_pages=2)
```

Output:
```json
{"event": "page_fetched", "source": "idealista", "run_id": "abc123", "page": 1}
{"event": "page_fetched", "source": "idealista", "run_id": "abc123", "page": 2}
{"event": "scraping_completed", "source": "idealista", "run_id": "abc123", "total_pages": 2}
```

---

## Development vs Production

### Development Mode

**Enabled when**: `DEBUG=true` or `ENVIRONMENT=development`

**Output format**: Colored console (human-readable)

**Features**:
- Colored by log level
- Key-value pairs shown inline
- Timestamps in local timezone
- Stack traces formatted nicely

**Example**:
```
2025-10-26T14:23:45.123456Z [info     ] scraping_started      source=idealista page=1
2025-10-26T14:23:47.456789Z [warning  ] rate_limit_approaching remaining_requests=10
2025-10-26T14:23:48.789012Z [error    ] scraping_failed       error='Connection timeout'
```

### Production Mode

**Enabled when**: `DEBUG=false` and `ENVIRONMENT=production`

**Output format**: JSON (machine-parseable)

**Features**:
- One JSON object per line
- Easy to parse with log aggregation tools
- Timestamps in UTC
- Consistent structure

**Example**:
```json
{"event": "scraping_started", "level": "info", "timestamp": "2025-10-26T14:23:45.123456Z", "logger": "src.scrapers.idealista", "source": "idealista", "page": 1}
{"event": "rate_limit_approaching", "level": "warning", "timestamp": "2025-10-26T14:23:47.456789Z", "logger": "src.scrapers.idealista", "remaining_requests": 10}
{"event": "scraping_failed", "level": "error", "timestamp": "2025-10-26T14:23:48.789012Z", "logger": "src.scrapers.idealista", "error": "Connection timeout"}
```

### Switching Modes

**Via environment variables**:
```bash
# Development
DEBUG=true
ENVIRONMENT=development

# Production
DEBUG=false
ENVIRONMENT=production
```

**Output differences**:

| Feature | Development | Production |
|---------|-------------|------------|
| Format | Colored console | JSON |
| Timestamps | Local timezone | UTC |
| Stack traces | Formatted | JSON field |
| Colors | Yes | No |
| Readability | High | Low (for humans) |
| Parseability | Low | High (for machines) |

---

## Integration with Sentry

Logs at **ERROR** level and above are automatically sent to Sentry (if configured):

```python
logger = get_logger(__name__)

# This log is sent to Sentry
logger.error("database_connection_failed",
    error=str(e),
    database_url="postgresql://localhost/lugar"
)

# This log is also sent to Sentry
logger.critical("out_of_memory",
    available_mb=50,
    required_mb=500
)

# These logs are NOT sent to Sentry (below ERROR level)
logger.info("scraping_started")
logger.warning("slow_query", duration_ms=1500)
```

### Adding Sentry Context

```python
from src.sentry_config import add_breadcrumb

logger = get_logger(__name__)

# Add breadcrumb (shows in Sentry for context)
add_breadcrumb("scraper", "Starting Idealista scrape", {"page": 1})

try:
    scrape_page()
except Exception as e:
    # Log error (sent to Sentry with breadcrumb context)
    logger.error("scraping_failed", error=str(e))
    raise
```

---

## Best Practices

### 1. Use Event Names, Not Sentences

```python
# ❌ Bad: Sentence-style message
logger.info("The scraper has started scraping idealista")

# ✅ Good: Event name with context
logger.info("scraping_started", source="idealista")
```

### 2. Add Context with Key-Value Pairs

```python
# ❌ Bad: No context
logger.error("Failed")

# ✅ Good: Rich context
logger.error("scraping_failed",
    source="idealista",
    page=3,
    error="Connection timeout",
    retry_attempt=2
)
```

### 3. Use Consistent Event Names

```python
# ✅ Good: Consistent naming pattern
logger.info("scraping_started")
logger.info("scraping_page_fetched")
logger.info("scraping_completed")
logger.error("scraping_failed")
```

### 4. Log at Appropriate Levels

```python
# DEBUG: Detailed diagnostic
logger.debug("parsing_listing", html_length=15234, selector=".listing-card")

# INFO: Normal operation
logger.info("listing_saved", listing_id=123, source="idealista")

# WARNING: Unexpected but handled
logger.warning("missing_optional_field", field="agency_fee", listing_id=123)

# ERROR: Operation failed
logger.error("database_save_failed", listing_id=123, error=str(e))

# CRITICAL: System failure
logger.critical("database_unreachable", attempts=5, last_error=str(e))
```

### 5. Include Duration for Operations

```python
import time

start = time.time()
result = expensive_operation()
duration = time.time() - start

logger.info("operation_completed",
    operation="scrape_idealista",
    duration_seconds=duration,
    items_processed=len(result)
)
```

### 6. Log Exceptions Properly

```python
try:
    risky_operation()
except ValueError as e:
    logger.error("validation_error",
        error=str(e),
        error_type=type(e).__name__,
        exc_info=True  # Includes full stack trace
    )
except Exception as e:
    logger.critical("unexpected_error",
        error=str(e),
        error_type=type(e).__name__,
        exc_info=True
    )
    raise
```

### 7. Use LogContext for Repeated Context

```python
# ❌ Bad: Repeat context in every log
logger.info("step_1_started", request_id="abc123", user_id=42)
logger.info("step_2_started", request_id="abc123", user_id=42)
logger.info("step_3_started", request_id="abc123", user_id=42)

# ✅ Good: Use context manager
with LogContext(logger, request_id="abc123", user_id=42) as ctx:
    ctx.info("step_1_started")
    ctx.info("step_2_started")
    ctx.info("step_3_started")
```

---

## Troubleshooting

### Logs Not Appearing

**Check log level**:
```bash
# In .env
LOG_LEVEL=DEBUG  # Try DEBUG to see all logs
```

**Verify logger setup**:
```python
from src.logging_config import get_logger

logger = get_logger(__name__)
logger.info("test_log")  # Should appear in console
```

### Logs in Wrong Format

**Check environment**:
```bash
# In .env
DEBUG=true  # For colored console output
DEBUG=false  # For JSON output
```

### Too Many Logs

**Increase log level**:
```bash
# In .env
LOG_LEVEL=WARNING  # Only WARNING and above
LOG_LEVEL=ERROR    # Only ERROR and CRITICAL
```

**Filter by module**:
```python
import logging

# Silence noisy module
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
```

### Logs Missing Context

**Use structured fields**:
```python
# ❌ Missing context
logger.info("operation_completed")

# ✅ With context
logger.info("operation_completed",
    operation="scrape",
    source="idealista",
    duration=45.2,
    items=23
)
```

---

## Related Documentation

- [Infrastructure Overview](09-infrastructure-overview.md)
- [Error Tracking with Sentry](19-error-tracking-sentry.md)
- [Prometheus Metrics](20-prometheus-metrics.md)
- [Testing Guide](04-testing.md)

---

**Next Steps**: Read [Error Tracking with Sentry](19-error-tracking-sentry.md) to learn how logs integrate with error monitoring.
