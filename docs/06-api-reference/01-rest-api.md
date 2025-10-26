# REST API Reference

**Last Updated**: 2025-10-26
**Base URL**: `http://localhost:8000`
**Version**: 0.1.0

---

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Common Responses](#common-responses)
4. [Endpoints](#endpoints)
   - [GET /](#get-)
   - [GET /health](#get-health)
   - [GET /config](#get-config)
   - [GET /listings](#get-listings)
   - [GET /listings/{listing_id}](#get-listingslisting_id)
   - [GET /stats](#get-stats)
   - [GET /metrics](#get-metrics)
5. [Error Handling](#error-handling)
6. [Examples](#examples)

---

## Overview

The Lugar REST API provides access to:
- Apartment listings with AI scores
- System health and configuration
- Statistics and metrics

**Technology**: FastAPI
**Documentation**: Auto-generated at `/docs` (Swagger UI)
**ReDoc**: Available at `/redoc`

---

## Authentication

**Current**: No authentication required (v0.1.0)

**Future**: JWT-based authentication planned for v0.2.0

---

## Common Responses

### Success Response
```json
{
  "count": 10,
  "data": [...]
}
```

### Error Response
```json
{
  "detail": "Error message"
}
```

### Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 404 | Not Found | Resource not found |
| 500 | Internal Server Error | Server error occurred |

---

## Endpoints

### GET /

**Description**: Root endpoint with API information

**Parameters**: None

**Response**:
```json
{
  "name": "Lugar API",
  "version": "0.1.0",
  "description": "AI-powered apartment finder",
  "docs": "/docs",
  "health": "/health"
}
```

**Example**:
```bash
curl http://localhost:8000/
```

---

### GET /health

**Description**: Health check for monitoring

**Parameters**: None

**Response**:
```json
{
  "status": "healthy",
  "database": "connected",
  "environment": "development"
}
```

**Status Values**:
- `healthy`: All services operational
- `unhealthy`: One or more services down

**Database Values**:
- `connected`: Database reachable
- `disconnected`: Database unreachable

**Example**:
```bash
curl http://localhost:8000/health
```

**Use Cases**:
- Kubernetes liveness/readiness probes
- Uptime monitoring
- Load balancer health checks

---

### GET /config

**Description**: Get sanitized configuration summary

**Parameters**: None

**Response**:
```json
{
  "environment": "development",
  "debug": false,
  "log_level": "INFO",
  "database_url": "localhost:5432",
  "telegram_configured": true,
  "ai_provider": "lm_studio",
  "ai_model": "Qwen2.5-14B-Instruct-Q6_K",
  "scrape_interval": 30,
  "notification_threshold": 70,
  "enabled_scrapers": ["idealista", "fotocasa"],
  "price_range": "€800-1400",
  "size_min": "50m²",
  "bedrooms_min": 1,
  "neighborhoods": ["Eixample", "Gràcia", "Sants"],
  "cache_enabled": true,
  "sentry_enabled": false
}
```

**Security Notes**:
- API keys are **redacted**
- Database password is **hidden**
- Only connection host/port shown

**Example**:
```bash
curl http://localhost:8000/config
```

---

### GET /listings

**Description**: Get listings with pagination and filtering

**Parameters**:

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| limit | integer | No | 50 | Maximum results to return (1-100) |
| offset | integer | No | 0 | Pagination offset |
| min_score | integer | No | null | Minimum AI score (0-100) |
| is_active | boolean | No | true | Filter by active status |

**Response**:
```json
{
  "count": 23,
  "limit": 50,
  "offset": 0,
  "listings": [
    {
      "id": 123,
      "external_id": "idealista-98765",
      "source": "idealista",
      "title": "Bright 2BR in Eixample",
      "url": "https://idealista.com/inmueble/98765",
      "price": 1200,
      "size": 75,
      "bedrooms": 2,
      "bathrooms": 1.0,
      "neighborhood": "Eixample",
      "address": "Carrer de Balmes, 123",
      "latitude": 41.3874,
      "longitude": 2.1644,
      "features": {
        "elevator": true,
        "balcony": true,
        "furnished": "partial"
      },
      "photos": [
        "https://cdn.idealista.com/photo1.jpg"
      ],
      "ai_score": 85,
      "ai_reasoning": "Excellent location, good price/size ratio",
      "ai_pros": ["balcony", "elevator", "quiet street"],
      "ai_cons": ["no parking"],
      "ai_red_flags": [],
      "is_active": true,
      "is_favorited": false,
      "first_seen_at": "2025-10-26T10:30:00Z",
      "updated_at": "2025-10-26T10:30:00Z"
    }
  ]
}
```

**Ordering**: Results ordered by AI score (highest first), then date (newest first)

**Examples**:

Get first 20 listings:
```bash
curl "http://localhost:8000/listings?limit=20"
```

Get high-scoring listings only:
```bash
curl "http://localhost:8000/listings?min_score=80"
```

Pagination (page 2):
```bash
curl "http://localhost:8000/listings?limit=20&offset=20"
```

Include inactive listings:
```bash
curl "http://localhost:8000/listings?is_active=false"
```

---

### GET /listings/{listing_id}

**Description**: Get a single listing by ID

**Path Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| listing_id | integer | Yes | Listing ID |

**Response**:
```json
{
  "id": 123,
  "external_id": "idealista-98765",
  "source": "idealista",
  "title": "Bright 2BR in Eixample",
  "url": "https://idealista.com/inmueble/98765",
  "price": 1200,
  "size": 75,
  "bedrooms": 2,
  "bathrooms": 1.0,
  "neighborhood": "Eixample",
  "features": {
    "elevator": true,
    "balcony": true
  },
  "ai_score": 85,
  "ai_reasoning": "Excellent location...",
  "is_active": true,
  "first_seen_at": "2025-10-26T10:30:00Z"
}
```

**Error Responses**:

404 Not Found:
```json
{
  "detail": "Listing not found"
}
```

**Example**:
```bash
curl http://localhost:8000/listings/123
```

---

### GET /stats

**Description**: Get statistics about listings

**Parameters**: None

**Response**:
```json
{
  "total_listings": 150,
  "active_listings": 120,
  "favorited_listings": 8,
  "score_distribution": {
    "high_80_100": 15,
    "medium_60_79": 45,
    "low_0_59": 60
  }
}
```

**Field Descriptions**:

| Field | Description |
|-------|-------------|
| total_listings | All listings in database |
| active_listings | Listings still available |
| favorited_listings | User-favorited listings |
| score_distribution.high_80_100 | Active listings with score ≥ 80 |
| score_distribution.medium_60_79 | Active listings with score 60-79 |
| score_distribution.low_0_59 | Active listings with score < 60 |

**Example**:
```bash
curl http://localhost:8000/stats
```

---

### GET /metrics

**Description**: Prometheus metrics endpoint

**Parameters**: None

**Response Format**: Prometheus text format

**Response Example**:
```
# HELP lugar_scraping_runs_total Total scraping runs
# TYPE lugar_scraping_runs_total counter
lugar_scraping_runs_total{source="idealista",status="success"} 45.0

# HELP lugar_ai_requests_total Total AI requests
# TYPE lugar_ai_requests_total counter
lugar_ai_requests_total{provider="lm_studio",model="Qwen2.5-14B",operation="filter"} 342.0

# HELP lugar_active_listings Number of active listings
# TYPE lugar_active_listings gauge
lugar_active_listings 120.0
```

**Content-Type**: `text/plain; version=0.0.4`

**Use Cases**:
- Prometheus scraping
- Grafana dashboards
- Monitoring/alerting

**Example**:
```bash
curl http://localhost:8000/metrics
```

**Prometheus Configuration**:
```yaml
scrape_configs:
  - job_name: 'lugar'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

---

## Error Handling

### Error Response Format

All errors return:
```json
{
  "detail": "Human-readable error message"
}
```

### Common Errors

**404 Not Found**:
```bash
curl http://localhost:8000/listings/99999
# {"detail": "Listing not found"}
```

**500 Internal Server Error**:
```json
{
  "detail": "Failed to fetch listings"
}
```

### Error Logging

All API errors are:
- Logged to console/files (see [Structured Logging](../04-development/11-structured-logging.md))
- Sent to Sentry if configured (see [Error Tracking](../04-development/19-error-tracking-sentry.md))

---

## Examples

### Get Best Listings (Python)

```python
import requests

response = requests.get(
    "http://localhost:8000/listings",
    params={"min_score": 80, "limit": 10}
)

listings = response.json()["listings"]

for listing in listings:
    print(f"{listing['title']} - €{listing['price']} - Score: {listing['ai_score']}")
```

### Monitor System Health (Bash)

```bash
#!/bin/bash

while true; do
    status=$(curl -s http://localhost:8000/health | jq -r '.status')
    echo "$(date): Status = $status"

    if [ "$status" != "healthy" ]; then
        echo "ALERT: System unhealthy!"
        # Send notification
    fi

    sleep 60
done
```

### Dashboard Stats (JavaScript)

```javascript
async function getStats() {
    const response = await fetch('http://localhost:8000/stats');
    const stats = await response.json();

    console.log(`Total: ${stats.total_listings}`);
    console.log(`Active: ${stats.active_listings}`);
    console.log(`High Score: ${stats.score_distribution.high_80_100}`);
}

getStats();
```

### Paginate Through All Listings (Python)

```python
import requests

def get_all_listings():
    all_listings = []
    offset = 0
    limit = 50

    while True:
        response = requests.get(
            "http://localhost:8000/listings",
            params={"limit": limit, "offset": offset, "is_active": True}
        )

        data = response.json()
        listings = data["listings"]

        if not listings:
            break

        all_listings.extend(listings)
        offset += limit

    return all_listings

listings = get_all_listings()
print(f"Total listings: {len(listings)}")
```

---

## Interactive Documentation

### Swagger UI

**URL**: `http://localhost:8000/docs`

**Features**:
- Interactive API testing
- Schema validation
- Try endpoints directly in browser
- Auto-generated from FastAPI

### ReDoc

**URL**: `http://localhost:8000/redoc`

**Features**:
- Clean, readable documentation
- Search functionality
- Code samples in multiple languages

---

## Rate Limiting

**Current**: No rate limiting (v0.1.0)

**Future**: Planned for v0.2.0
- 100 requests/minute per IP
- 1000 requests/hour per IP

---

## CORS

**Current**: CORS disabled (v0.1.0)

**Future**: Configurable via `CORS_ORIGINS` environment variable

---

## Related Documentation

- [Infrastructure Overview](../04-development/09-infrastructure-overview.md)
- [Database Models Reference](03-database-models.md)
- [Prometheus Metrics](../04-development/20-prometheus-metrics.md)
- [Error Tracking](../04-development/19-error-tracking-sentry.md)

---

**Next Steps**: Explore the API interactively at [http://localhost:8000/docs](http://localhost:8000/docs)
