# MCP Server Setup for Lugar Development

This guide explains how to configure Model Context Protocol (MCP) servers for accelerated development with Claude Code.

## What are MCP Servers?

MCP servers provide Claude Code with specialized capabilities:

- **postgres**: Direct database query execution and schema inspection
- **puppeteer**: Browser automation for scraper testing
- **google-maps**: Location services for neighborhood analysis

## Prerequisites

- Claude Desktop or Claude Code installed
- Node.js 18+ (for puppeteer and google-maps MCP servers)
- PostgreSQL running locally or accessible remotely

## Installation

### 1. Postgres MCP Server

**Purpose**: Query database, inspect schema, run migrations without switching tools.

**Setup**:

```bash
# Install postgres MCP server globally
npm install -g @modelcontextprotocol/server-postgres

# Or use npx (no installation needed)
# Claude will use: npx -y @modelcontextprotocol/server-postgres
```

**Configuration** (add to Claude Desktop settings):

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Linux**: `~/.config/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-postgres",
        "postgresql://postgres:postgres@localhost:5432/lugar"
      ]
    }
  }
}
```

**Environment Variable Approach** (recommended for security):

```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres"],
      "env": {
        "POSTGRES_URL": "postgresql://postgres:postgres@localhost:5432/lugar"
      }
    }
  }
}
```

**Usage Examples**:

- "Show me all listings from the last 24 hours"
- "What's the schema for the listings table?"
- "Run this migration: ALTER TABLE listings ADD COLUMN ai_score INTEGER"
- "Count listings by neighborhood"

### 2. Puppeteer MCP Server

**Purpose**: Test scrapers with real browser automation, debug JavaScript rendering issues.

**Setup**:

```bash
# Install puppeteer MCP server globally
npm install -g @modelcontextprotocol/server-puppeteer

# Or use npx
# Claude will use: npx -y @modelcontextprotocol/server-puppeteer
```

**Configuration**:

```json
{
  "mcpServers": {
    "puppeteer": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-puppeteer"]
    }
  }
}
```

**Advanced Configuration** (with custom options):

```json
{
  "mcpServers": {
    "puppeteer": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-puppeteer"],
      "env": {
        "PUPPETEER_HEADLESS": "true",
        "PUPPETEER_TIMEOUT": "30000"
      }
    }
  }
}
```

**Usage Examples**:

- "Navigate to idealista.com and screenshot the search results"
- "Test if this listing URL loads correctly: https://..."
- "Extract all apartment cards from this Fotocasa page"
- "Check if this site requires JavaScript rendering"

### 3. Google Maps MCP Server

**Purpose**: Geocode addresses, calculate commute times, analyze neighborhoods.

**Setup**:

```bash
# Install google-maps MCP server globally
npm install -g @modelcontextprotocol/server-google-maps

# Or use npx
# Claude will use: npx -y @modelcontextprotocol/server-google-maps
```

**API Key Required**:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project or select existing
3. Enable **Maps JavaScript API**, **Geocoding API**, **Places API**
4. Create API key under "Credentials"
5. Restrict key to:
   - **Application restrictions**: None (for local dev)
   - **API restrictions**: Maps JavaScript API, Geocoding API, Places API

**Configuration**:

```json
{
  "mcpServers": {
    "google-maps": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-google-maps"],
      "env": {
        "GOOGLE_MAPS_API_KEY": "YOUR_API_KEY_HERE"
      }
    }
  }
}
```

**Security Best Practice** - Use environment variable:

```bash
# Add to ~/.zshrc or ~/.bashrc
export GOOGLE_MAPS_API_KEY="YOUR_API_KEY_HERE"
```

Then reference in config:

```json
{
  "mcpServers": {
    "google-maps": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-google-maps"],
      "env": {
        "GOOGLE_MAPS_API_KEY": "${GOOGLE_MAPS_API_KEY}"
      }
    }
  }
}
```

**Usage Examples**:

- "Geocode this address: Carrer de Mallorca 401, Barcelona"
- "Calculate commute time from Eixample to Plaça de Catalunya at 9am"
- "Find nearby metro stations within 500m of this listing"
- "Get neighborhood info for coordinates 41.3851, 2.1734"

## Complete Configuration Example

**Full `claude_desktop_config.json`** with all 3 MCP servers:

```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres"],
      "env": {
        "POSTGRES_URL": "postgresql://postgres:postgres@localhost:5432/lugar"
      }
    },
    "puppeteer": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-puppeteer"],
      "env": {
        "PUPPETEER_HEADLESS": "true"
      }
    },
    "google-maps": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-google-maps"],
      "env": {
        "GOOGLE_MAPS_API_KEY": "${GOOGLE_MAPS_API_KEY}"
      }
    }
  }
}
```

## Verification

After adding MCP servers to config:

1. **Restart Claude Desktop** completely (quit and reopen)
2. **Check MCP status** in Claude Code:

   ```
   Ask Claude: "What MCP servers are available?"
   ```

3. **Test each server**:

   ```
   postgres: "Show me the database schema"
   puppeteer: "Navigate to google.com and take a screenshot"
   google-maps: "Geocode 'Barcelona, Spain'"
   ```

## Troubleshooting

### Postgres MCP Not Working

**Error**: "Connection refused" or "database does not exist"

**Solutions**:

1. Check PostgreSQL is running:

   ```bash
   docker-compose ps postgres
   # or
   pg_isready -h localhost -p 5432
   ```

2. Verify DATABASE_URL is correct:

   ```bash
   psql postgresql://postgres:postgres@localhost:5432/lugar
   ```

3. Create database if missing:

   ```bash
   createdb lugar
   ```

### Puppeteer MCP Not Working

**Error**: "Failed to launch browser"

**Solutions**:

1. Install Chrome/Chromium:

   ```bash
   # macOS
   brew install --cask google-chrome

   # Ubuntu/Debian
   sudo apt-get install chromium-browser
   ```

2. Clear npx cache:

   ```bash
   npx clear-npx-cache
   ```

3. Install puppeteer manually:

   ```bash
   npm install -g puppeteer
   ```

### Google Maps MCP Not Working

**Error**: "Invalid API key" or "API not enabled"

**Solutions**:

1. Verify API key is set:

   ```bash
   echo $GOOGLE_MAPS_API_KEY
   ```

2. Check APIs are enabled in Google Cloud Console:
   - Maps JavaScript API
   - Geocoding API
   - Places API
3. Remove API restrictions temporarily for testing
4. Check billing is enabled (required for Maps API)

### MCP Server Not Detected

**Error**: "No MCP servers available"

**Solutions**:

1. Check config file location:

   ```bash
   # macOS
   cat ~/Library/Application\ Support/Claude/claude_desktop_config.json

   # Linux
   cat ~/.config/Claude/claude_desktop_config.json
   ```

2. Validate JSON syntax:

   ```bash
   # macOS
   python3 -m json.tool ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

3. Restart Claude Desktop completely
4. Check Node.js version:

   ```bash
   node --version  # Should be 18+
   ```

## Cost Considerations

**Postgres MCP**: Free (local server)
**Puppeteer MCP**: Free (local browser)
**Google Maps MCP**:

- Geocoding: $5 per 1000 requests (first $200/month free)
- Directions: $5 per 1000 requests
- Places: $17 per 1000 requests
- **Estimated cost for Lugar**: <$5/month (development only)

**Production Note**: For production, consider caching geocoding results to minimize API calls.

## Development Workflows

### Scraper Development with Puppeteer

```
1. "Navigate to idealista.com and search for apartments in Eixample"
2. "Screenshot the results page"
3. "Extract HTML for the first listing card"
4. "Test if price parsing works with this HTML"
```

### Database Queries with Postgres

```
1. "Show me the most recent 10 listings"
2. "Count listings by source (idealista, fotocasa)"
3. "Find all listings with ai_score > 80"
4. "Delete test listings with external_id starting with 'test_'"
```

### Location Analysis with Google Maps

```
1. "Geocode all listings missing coordinates"
2. "Calculate distance from each listing to Plaça de Catalunya"
3. "Find listings within 10 min walk of metro station"
4. "Get neighborhood data for top-scored listings"
```

## Security Best Practices

1. **Never commit API keys** to git
2. **Use environment variables** for all secrets
3. **Restrict API keys** to specific IPs (production)
4. **Enable billing alerts** in Google Cloud
5. **Rotate keys regularly** (every 90 days)
6. **Use separate keys** for dev/staging/production

## Next Steps

After MCP setup:

1. Test each server with simple queries
2. Integrate MCP queries into development workflow
3. Document common MCP queries in custom commands
4. Set up API key rotation schedule
5. Monitor Google Maps API usage

## Resources

- [MCP Documentation](https://modelcontextprotocol.io/)
- [Postgres MCP Server](https://github.com/modelcontextprotocol/servers/tree/main/src/postgres)
- [Puppeteer MCP Server](https://github.com/modelcontextprotocol/servers/tree/main/src/puppeteer)
- [Google Maps API Documentation](https://developers.google.com/maps/documentation)
- [Claude Desktop Settings](https://docs.anthropic.com/claude/docs/model-context-protocol)

---

**Last Updated**: 2025-01-26
**Status**: MCP Servers Configured
