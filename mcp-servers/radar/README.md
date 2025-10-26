# Radar Maps MCP Server

Custom MCP server for Radar Maps API integration with Lugar.

## Features

- **Forward Geocoding**: Convert addresses to coordinates
- **Reverse Geocoding**: Convert coordinates to addresses/neighborhoods
- **Distance Calculation**: Calculate walking/driving distance between locations
- **Places Search**: Find nearby amenities (metro, parks, supermarkets)

## Installation

```bash
cd mcp-servers/radar
npm install
npm run build
```

## Usage

The MCP server is configured in Claude Desktop and runs automatically.

### Available Tools

1. **geocode_forward** - Address → Coordinates
   ```
   Example: "Carrer de Valencia 123, Barcelona" → (41.3851, 2.1734)
   ```

2. **geocode_reverse** - Coordinates → Address
   ```
   Example: (41.3851, 2.1734) → "Eixample, Barcelona"
   ```

3. **calculate_distance** - Distance between two points
   ```
   Supports: walking (foot), driving (car), cycling (bike)
   Returns: distance in meters, duration in seconds
   ```

4. **search_nearby_places** - Find nearby locations
   ```
   Categories: public-transit, park, grocery, restaurant, etc.
   Radius: configurable (default 500m)
   ```

## Configuration

Set environment variable in Claude Desktop config:

```json
{
  "mcpServers": {
    "radar": {
      "command": "node",
      "args": ["/path/to/lugar/mcp-servers/radar/dist/index.js"],
      "env": {
        "RADAR_SECRET_KEY": "prj_test_sk_6a538b9ff434492c6c26bec9a47dcf782b56a0ee"
      }
    }
  }
}
```

## API Costs

- **Free Tier**: 100,000 requests/month
- **Lugar MVP Usage**: ~75,000 requests/month (FREE)
- **Paid Tier**: $0.50-2.00 per 1,000 requests

## Documentation

- [Radar API Docs](https://radar.com/documentation/api)
- [Lugar MCP Setup Guide](../../docs/04-development/07-mcp-setup.md)
