# Background Jobs Guide

**Last Updated**: 2025-10-26

---

## Scheduler Overview

**Technology**: APScheduler
**File**: `src/scheduler.py`
**Purpose**: Run scraping jobs periodically

---

## Starting the Scheduler

```bash
source venv/bin/activate
python -m src.scheduler
```

**Output**:
```
[info] scheduler_starting
[info] database_connected
[info] scheduler_started interval_minutes=30
```

---

## How It Works

```python
# Every 30 minutes (configurable):
1. Check database health
2. Run all enabled scrapers
3. Filter new listings with AI
4. Save to database
5. Send notifications for high scores
```

---

## Configuration

**Interval** (`.env`):
```bash
SCRAPE_INTERVAL_MINUTES=30
```

---

## Graceful Shutdown

```bash
# Press Ctrl+C
^C
[info] scheduler_stopping
[info] scheduler_stopped
```

---

## Logs

```bash
# View logs
tail -f logs/lugar.log | grep scheduler
```

---

## Related Documentation

- [Infrastructure Overview](09-infrastructure-overview.md)
- [Prometheus Metrics](20-prometheus-metrics.md)
