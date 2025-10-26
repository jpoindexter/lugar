# Prometheus Metrics Guide

**Last Updated**: 2025-10-26

---

## Metrics Endpoint

**URL**: `http://localhost:8000/metrics`

---

## Available Metrics

### Scraping Metrics

```prometheus
# Total scraping runs
lugar_scraping_runs_total{source="idealista",status="success"}

# Scraping duration (seconds)
lugar_scraping_duration_seconds{source="idealista"}

# Listings scraped
lugar_listings_scraped_total{source="idealista"}

# Scraping errors
lugar_scraping_errors_total{source="idealista",error_type="timeout"}
```

### AI Metrics

```prometheus
# AI requests
lugar_ai_requests_total{provider="lm_studio",model="Qwen2.5-14B",operation="filter"}

# Tokens used
lugar_ai_tokens_used_total{provider="lm_studio",type="input"}

# AI cost (USD)
lugar_ai_cost_usd_total{provider="anthropic"}

# AI request duration
lugar_ai_request_duration_seconds{provider="lm_studio"}
```

### Listing Metrics

```prometheus
# Active listings
lugar_active_listings

# Favorited listings
lugar_favorited_listings

# Listings by score bucket
lugar_listings_by_score{score_bucket="80_100"}
```

---

## Prometheus Configuration

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'lugar'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

---

## Recording Metrics

```python
from src.metrics import record_scraping_run

record_scraping_run(
    source="idealista",
    duration=45.2,
    success=True,
    listings_found=23,
    pages_scraped=3
)
```

---

## Related Documentation

- [Infrastructure Overview](09-infrastructure-overview.md)
- [REST API Reference](../06-api-reference/01-rest-api.md)
