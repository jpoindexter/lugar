# OpenStreetMap MCP Server

Custom MCP server for OpenStreetMap/Nominatim API integration with Lugar.

## Features

- **Forward Geocoding**: Convert addresses to coordinates (Nominatim)
- **Reverse Geocoding**: Convert coordinates to addresses (Nominatim)
- **Distance Calculation**: Calculate walking/driving/cycling distance (OSRM)
- **Places Search**: Find nearby amenities using Overpass API

## Installation

```bash
cd mcp-servers/openstreetmap
npm install
npm run build
```

## Usage

The MCP server is configured in Claude Desktop and runs automatically.

### Available Tools

1. **osm_geocode_forward** - Address → Coordinates
   ```
   Example: "Carrer de Valencia 123, Barcelona" → (41.3851, 2.1734)
   ```

2. **osm_geocode_reverse** - Coordinates → Address
   ```
   Example: (41.3851, 2.1734) → "Eixample, Barcelona"
   ```

3. **osm_calculate_distance** - Distance between two points
   ```
   Supports: walking (foot), driving (car), cycling (bike)
   Returns: distance in meters, duration in seconds
   Uses: OSRM (Open Source Routing Machine)
   ```

4. **osm_search_places** - Find nearby locations
   ```
   Uses: Overpass API (OSM's query service)
   Amenities: subway, supermarket, park, restaurant, pharmacy, etc.
   Radius: configurable (default 500m)
   ```

## Configuration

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

**Note**: No API key required! OpenStreetMap services are free.

## API Costs & Limits

- **Nominatim (Geocoding)**: FREE
  - Limit: 1 request/second (enforced by rate limiter)
  - Usage Policy: https://operations.osmfoundation.org/policies/nominatim/

- **OSRM (Routing)**: FREE, unlimited
  - Public server: https://router.project-osrm.org
  - Can self-host for more control

- **Overpass API (Places)**: FREE
  - Limit: ~10,000 queries/day (public instances)
  - Timeout: 5 seconds per query

## Comparison with Radar

| Feature | OSM/Nominatim | Radar Maps |
|---------|---------------|------------|
| **Geocoding** | Good | Excellent |
| **Accuracy** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Rate Limit** | 1 req/sec | 100K/month |
| **Cost** | FREE | FREE (100K) |
| **Self-Hostable** | ✅ Yes | ❌ No |
| **Barcelona Data** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

## Usage Policy

Please respect OpenStreetMap's usage policy:

1. **Rate Limiting**: Maximum 1 request/second for Nominatim (enforced automatically)
2. **User-Agent**: Always includes identifying header
3. **Attribution**: Credit OpenStreetMap contributors
4. **No Heavy Use**: Not for bulk geocoding (>1000s addresses)
5. **Consider Hosting**: For high-volume use, host your own Nominatim instance

See: https://operations.osmfoundation.org/policies/nominatim/

## Documentation

- [Nominatim API](https://nominatim.org/release-docs/latest/api/Overview/)
- [OSRM API](https://project-osrm.org/docs/v5.24.0/api/)
- [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)
- [Lugar Geo Provider Guide](../../docs/04-development/22-geo-providers.md)

---

**Status**: ✅ Ready for use (build required)
**Cost**: FREE (no API key needed)
**Rate Limit**: 1 req/sec (Nominatim), unlimited (OSRM/Overpass)
