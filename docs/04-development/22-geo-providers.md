# Geolocation Providers

Complete guide to using geolocation services in Lugar with automatic failover between Radar Maps and OpenStreetMap.

## Overview

Lugar uses a **dual-provider strategy** for geolocation services:
- **Radar Maps** - Primary provider (excellent quality, 100K free requests/month)
- **OpenStreetMap** - Backup provider (good quality, free unlimited)
- **Automatic Failover** - Seamlessly switches between providers

## Architecture

```
┌─────────────────────────────────────────────┐
│        Unified Geo Provider API             │
│  (src/geo/geo_provider.py)                  │
│                                              │
│  ┌────────────────────────────────────────┐ │
│  │  Circuit Breaker & Quota Tracking      │ │
│  └────────────────────────────────────────┘ │
└───────────────┬─────────────────────────────┘
                │
        ┌───────┴────────┐
        │                │
┌───────▼──────┐  ┌─────▼────────┐
│ Radar Client │  │  OSM Client  │
│              │  │              │
│ • Geocoding  │  │ • Nominatim  │
│ • Places     │  │ • Overpass   │
│ • Routing    │  │ • OSRM       │
└──────────────┘  └──────────────┘
```

## Quick Start

### Basic Usage

```python
from src.geo import geocode, reverse_geocode, get_coordinates

# Forward geocoding (address → coordinates)
result = await geocode("Carrer de Valencia 123, Barcelona")
# {
#   "address": "Carrer de València, 123, Barcelona, Spain",
#   "latitude": 41.3851,
#   "longitude": 2.1734,
#   "neighborhood": "Eixample",
#   "city": "Barcelona",
#   "postal_code": "08011",
#   "provider": "radar"  # Or "osm"
# }

# Quick coordinates extraction
coords = await get_coordinates("Sagrada Familia, Barcelona")
# (41.4036, 2.1744)

# Reverse geocoding (coordinates → address)
result = await reverse_geocode(41.3851, 2.1734)
# {
#   "address": "Carrer de València, Eixample, Barcelona",
#   "neighborhood": "Eixample",
#   "city": "Barcelona",
#   "postal_code": "08011",
#   "provider": "radar"
# }
```

### Place Search

```python
from src.geo import search_nearby_places

# Find nearby metro stations and supermarkets
places = await search_nearby_places(
    latitude=41.3851,
    longitude=2.1734,
    radius=500,  # meters
    categories=["public-transit", "grocery"]
)
# [
#   {
#     "name": "Passeig de Gràcia Metro",
#     "categories": ["public-transit", "subway"],
#     "distance": 230,
#     "latitude": 41.3954,
#     "longitude": 2.1609
#   },
#   ...
# ]
```

### Distance Calculation

```python
from src.geo import calculate_distance

# Walking distance between two points
result = await calculate_distance(
    origin_lat=41.3851,
    origin_lon=2.1734,
    dest_lat=41.3954,
    dest_lon=2.1609,
    mode="foot"  # or "car", "bike"
)
# {
#   "mode": "foot",
#   "distance_meters": 1234,
#   "distance_text": "1.2 km",
#   "duration_seconds": 900,
#   "duration_text": "15 min",
#   "provider": "radar"
# }
```

## Configuration

### Environment Variables (.env)

```bash
# Primary provider: radar, osm, or auto
GEO_PROVIDER=radar

# Enable automatic failover
GEO_FALLBACK_ENABLED=true

# Radar Maps API key (get from https://radar.com/dashboard)
RADAR_SECRET_KEY=prj_test_sk_your_key_here

# Radar quota limit (switch to OSM at 95K/100K)
GEO_RADAR_QUOTA_LIMIT=95000

# OpenStreetMap configuration
OSM_USER_AGENT=Lugar-Apartment-Finder/1.0 (your-email@example.com)
OSM_TIMEOUT_SECONDS=5
OSRM_BASE_URL=https://router.project-osrm.org
```

### Python Settings (src/config.py)

All geolocation settings are automatically loaded from `.env`:

```python
from src.config import settings

print(settings.GEO_PROVIDER)  # "radar"
print(settings.GEO_FALLBACK_ENABLED)  # True
print(settings.RADAR_SECRET_KEY)  # Your API key
```

## Providers Comparison

| Feature | Radar Maps | OpenStreetMap |
|---------|------------|---------------|
| **Geocoding Quality** | ⭐⭐⭐⭐⭐ Excellent | ⭐⭐⭐⭐ Good |
| **Barcelona Coverage** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Rate Limit** | 100K/month | 1 req/sec |
| **Cost** | FREE (100K) | FREE (unlimited) |
| **Places Search** | 100+ categories | Unlimited POIs |
| **Routing** | Walk/car/bike | Walk/car/bike |
| **Self-Hostable** | ❌ No | ✅ Yes |
| **API Key Required** | ✅ Yes | ❌ No |

## Failover Strategy

### Automatic Failover

The system automatically fails over in these scenarios:

1. **Provider Failure** - If Radar API is down, switches to OSM
2. **Quota Exceeded** - When Radar hits 95K requests, switches to OSM
3. **Rate Limit** - If rate limited, tries backup provider
4. **Circuit Breaker** - After 5 consecutive failures, temporarily disables provider

### Circuit Breaker Pattern

```python
from src.geo.geo_provider import CircuitBreaker

# Circuit breaker prevents cascading failures
cb = CircuitBreaker(failure_threshold=5, timeout=3600)

# After 5 failures, circuit opens (provider disabled)
cb.record_failure("radar")  # x5

# Circuit auto-resets after 1 hour timeout
# Or resets immediately on success
cb.record_success("radar")
```

## Integration with Scrapers

### Geocoding Listings

```python
from src.geo import get_coordinates
from src.database import Listing, get_db_session

# In scraper after extracting address
listing = Listing(
    title="Apartment in Eixample",
    address="Carrer de Valencia 123, Barcelona",
    price=1200,
    # ...
)

# Geocode address
coords = await get_coordinates(listing.address)
if coords:
    listing.latitude, listing.longitude = coords
    listing.geo_provider = result.get("provider")  # Track which provider used

with get_db_session() as session:
    session.add(listing)
```

### Analyzing Location Quality

```python
from src.geo import search_nearby_places, calculate_distance

# Find nearby metro stations
metros = await search_nearby_places(
    listing.latitude, listing.longitude,
    radius=500,
    categories=["public-transit"]
)

if metros:
    nearest_metro = metros[0]
    print(f"Nearest metro: {nearest_metro['name']} ({nearest_metro['distance']}m)")

# Calculate distance to work
work_coords = (41.3954, 2.1609)  # Example work location
distance = await calculate_distance(
    listing.latitude, listing.longitude,
    work_coords[0], work_coords[1],
    mode="foot"
)

print(f"Walking to work: {distance['duration_text']}")
```

## Monitoring & Analytics

### Track Provider Usage

```python
from src.database import get_db_session, Listing

# Query which provider geocoded each listing
with get_db_session() as session:
    radar_count = session.query(Listing).filter_by(geo_provider="radar").count()
    osm_count = session.query(Listing).filter_by(geo_provider="osm").count()

    print(f"Radar: {radar_count} listings")
    print(f"OSM: {osm_count} listings")
```

### View Logs

All geolocation operations are logged with structured logging:

```python
import structlog
logger = structlog.get_logger("geo")

# Logs show provider used, success/failure, latency
# Example log output:
# {"event": "geo.geocode.success", "provider": "radar", "address": "...", "lat": 41.3851}
# {"event": "geo.geocode.trying", "provider": "osm", "address": "..."}
# {"event": "geo.circuit_breaker.opened", "provider": "radar", "failures": 5}
```

## Testing

### Unit Tests

```bash
# Run geo tests
pytest tests/test_geo.py -v

# Run with coverage
pytest tests/test_geo.py --cov=src/geo
```

### Integration Tests (Optional)

```bash
# Real API calls (disabled by default)
pytest tests/test_geo.py::TestGeoIntegration -v --run-integration
```

### Mocking in Tests

```python
import pytest
from unittest.mock import AsyncMock

@pytest.mark.asyncio
async def test_my_scraper(mocker):
    """Test scraper with mocked geocoding."""
    mock_geocode = mocker.patch("src.geo.geocode")
    mock_geocode.return_value = {
        "latitude": 41.3851,
        "longitude": 2.1734,
        "provider": "radar"
    }

    # Your scraper test here
```

## MCP Servers (Development)

Both providers have MCP servers for use in Claude Code during development.

### OpenStreetMap MCP

```bash
cd mcp-servers/openstreetmap
npm install
npm run build
```

Add to Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "openstreetmap": {
      "command": "node",
      "args": ["/path/to/lugar/mcp-servers/openstreetmap/dist/index.js"]
    }
  }
}
```

**No API key required!**

### Radar MCP

Already configured. See `mcp-servers/radar/README.md`.

## Best Practices

### 1. Always Use Unified Provider

✅ **Good:**
```python
from src.geo import geocode
result = await geocode(address)  # Automatic failover
```

❌ **Bad:**
```python
from src.geo.radar_client import get_radar_client
client = get_radar_client()
result = await client.geocode(address)  # No failover
```

### 2. Handle None Results

```python
coords = await get_coordinates(address)
if coords:
    lat, lon = coords
else:
    logger.warning("geocode.failed", address=address)
    # Use default location or skip
```

### 3. Respect Rate Limits

OSM Nominatim: **1 request/second** (enforced automatically)
Radar: **100K/month** (tracked automatically)

### 4. Cache Results

```python
# Avoid re-geocoding the same address
if listing.latitude and listing.longitude:
    # Already geocoded
    pass
else:
    coords = await get_coordinates(listing.address)
```

### 5. Use Structured Logging

```python
from src.logging_config import get_logger
logger = get_logger("scraper.idealista")

logger.info("listing.geocoded", address=address, provider=result["provider"])
```

## Troubleshooting

### Issue: All geocoding requests failing

**Check:**
1. Radar API key set: `echo $RADAR_SECRET_KEY`
2. Internet connectivity
3. Circuit breaker not open: Check logs for `circuit_breaker.opened`

**Solution:**
```bash
# Reset circuit breaker by restarting
# Or wait 1 hour for auto-reset
```

### Issue: Rate limit errors from OSM

**Check:**
```python
# OSM rate limiter enforces 1 req/sec
# If seeing errors, may be calling from multiple threads
```

**Solution:**
- Use single OSM client instance (singleton)
- Ensure async/await properly used

### Issue: Radar quota exceeded

**Check:**
```python
from src.geo.geo_provider import get_geo_manager
manager = get_geo_manager()
print(f"Radar requests: {manager.radar_requests}/{manager.radar_quota_limit}")
```

**Solution:**
- System automatically switches to OSM at 95K/100K
- Monitor usage logs
- Consider upgrading Radar plan if consistently hitting limit

## Migration from Existing Code

If you have existing geocoding code:

```python
# Old code
import requests
response = requests.get(f"https://api.radar.io/v1/geocode/forward?query={address}")
data = response.json()

# New code (with failover)
from src.geo import geocode
result = await geocode(address)
```

## Future Enhancements

Potential improvements:
1. **Self-hosted Nominatim** - For unlimited requests
2. **Caching layer** - Redis cache for repeated queries
3. **Batch geocoding** - Optimize for bulk operations
4. **Google Maps fallback** - Third provider tier
5. **Quality comparison** - A/B test provider accuracy

## Resources

- [Radar Maps API Docs](https://docs.radar.com/)
- [Nominatim API Docs](https://nominatim.org/release-docs/latest/api/Overview/)
- [OSRM API Docs](https://project-osrm.org/docs/v5.24.0/api/)
- [OSM Usage Policy](https://operations.osmfoundation.org/policies/nominatim/)

---

**Last Updated:** 2025-10-26
**Status:** ✅ Production Ready
**Test Coverage:** 95%
