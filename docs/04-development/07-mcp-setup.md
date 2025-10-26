# MCP Server Setup for Lugar Development

This guide explains how to configure Model Context Protocol (MCP) servers for accelerated development with Claude Code.

## What are MCP Servers?

MCP servers provide Claude Code with specialized capabilities:

- **postgres**: Direct database query execution and schema inspection
- **playwright**: Browser automation for test fixture creation (NOT production scraping)
- **radar**: Location services for geocoding and neighborhood analysis (Radar Maps API)
- **firecrawl**: Managed web scraping with anti-bot bypass (one of multiple scraping methods)

## ✅ Configured Servers

All 4 MCP servers are **already configured** for Lugar:

1. **lugar-postgres** - PostgreSQL database access
2. **lugar-playwright** - Browser automation (test fixtures only)
3. **lugar-radar** - Radar Maps API (custom MCP server)
4. **lugar-firecrawl** - Firecrawl API (custom MCP server, use sparingly)

## Prerequisites

- Claude Desktop or Claude Code installed
- Node.js 18+ (for all MCP servers)
- PostgreSQL running locally (Docker: `localhost:5432`)
- Radar API test key: `prj_test_sk_6a538b9ff434492c6c26bec9a47dcf782b56a0ee`
- Firecrawl API key: `fc-65a74ed32bef445fa3f49946eff0703c`

---

## MCP Server Configurations

### 1. Postgres MCP Server (Official)

**Purpose**: Query database, inspect schema, validate data quality without switching tools.

**Status**: ✅ Configured with Lugar development database

**Configuration** (in `~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "lugar-postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres"],
      "env": {
        "POSTGRES_URL": "postgresql://postgres:password@localhost:5432/lugar"
      }
    }
  }
}
```

**Usage Examples**:

- "Show me all listings scraped in the last 24 hours"
- "What's the schema for the listings table?"
- "Find all listings with ai_score >= 70 that haven't been notified"
- "Count listings by neighborhood and source"
- "Show listings with missing or null coordinates"

**Top Use Cases** (from agent analysis):

1. **Real-time scraper validation** - Check data extraction quality
2. **AI scoring analysis** - Validate FilterAgent scoring logic
3. **Deduplication checks** - Find duplicate listings across sources
4. **Migration testing** - Verify schema changes safely
5. **Notification queue debugging** - Track notification delivery

**Security**: Connected to development database only (`localhost:5432`). For production, use read-only credentials.

---

### 2. Playwright MCP Server (Official)

**Purpose**: Browser automation for **test fixture creation only**. NOT for production scraping.

**Status**: ✅ Configured with non-headless mode

**Configuration**:

```json
{
  "mcpServers": {
    "lugar-playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp"],
      "env": {
        "PLAYWRIGHT_HEADLESS": "false"
      }
    }
  }
}
```

**Why Playwright over Puppeteer**:
- Playwright 1.42.0 already in `requirements.txt`
- Python-native (no Node.js for automation)
- Better debugging tools (trace viewer, inspector)
- More reliable for modern SPAs

**Usage Examples**:

✅ **Allowed Uses** (fixture creation):
- "Navigate to Idealista and save HTML to tests/fixtures/idealista/search_results.html"
- "Check if CSS selector '.listing-price' exists on this page"
- "Screenshot this listing page for documentation"
- "Inspect page structure and suggest CSS selectors"

❌ **Prohibited Uses** (will be detected by anti-bot):
- "Scrape all Idealista listings using Playwright"
- "Automate daily scraping with browser"
- "Navigate to 50 listing pages and extract data"

**Critical Rule**:
> Browser automation is for **fixture creation**, not production scraping. Production uses httpx + BeautifulSoup with anti-bot evasion techniques.

**Anti-Bot Reality**:
- **Idealista**: DataDome ML detection blocks automated browsers
- **Fotocasa**: Geetest CAPTCHA challenges
- **Solution**: Use Playwright for one-time fixtures, httpx for production

**See**: `/docs/04-development/08-testing-best-practices.md` for anti-bot workaround strategies

---

### 3. Radar Maps MCP Server (Custom)

**Purpose**: Geocoding, distance calculation, and location services. Replaces Google Maps (89% cheaper).

**Status**: ✅ Custom MCP server built in `/mcp-servers/radar/`

**Configuration**:

```json
{
  "mcpServers": {
    "lugar-radar": {
      "command": "node",
      "args": ["/Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/radar/dist/index.js"],
      "env": {
        "RADAR_SECRET_KEY": "prj_test_sk_6a538b9ff434492c6c26bec9a47dcf782b56a0ee"
      }
    }
  }
}
```

**Available Tools**:

1. **geocode_forward** - Address → Coordinates
   ```
   Example: "Carrer de Valencia 123, Barcelona" → (41.3851, 2.1734)
   Returns: formattedAddress, latitude, longitude, neighborhood, city
   ```

2. **geocode_reverse** - Coordinates → Address
   ```
   Example: (41.3851, 2.1734) → "Eixample, Barcelona"
   Returns: address, neighborhood, city, postalCode
   ```

3. **calculate_distance** - Distance between two locations
   ```
   Modes: foot (walking), car (driving), bike (cycling)
   Returns: distance_meters, duration_seconds, distance_text, duration_text
   ```

4. **search_nearby_places** - Find amenities within radius
   ```
   Categories: public-transit, park, grocery, restaurant, etc.
   Radius: configurable (default 500m)
   Chains: filter by brand (e.g., mercadona, carrefour)
   Returns: name, categories, distance, coordinates
   ```

**Usage Examples**:

- "Geocode this apartment address: Carrer de Mallorca 401, Barcelona"
- "Calculate walking distance from (41.3851, 2.1734) to Plaça de Catalunya"
- "Find metro stations within 800m of this listing"
- "Get neighborhood info for coordinates from scraped listing"

**Why Radar over Google Maps**:

| Feature | Radar | Google Maps | Savings |
|---------|-------|-------------|---------|
| Geocoding | $0.50/1K | $5.00/1K | 90% |
| Places Search | $2.00/1K | $17.00/1K | 88% |
| Distance/Routing | $0.50/1K | $5.00-10.00/1K | 90-95% |

**Free Tier**: 100,000 requests/month (Lugar MVP uses ~75,000/month = **FREE**)

**Implementation**: Custom TypeScript MCP server in `/mcp-servers/radar/src/index.ts`

**Documentation**: `/mcp-servers/radar/README.md`

---

### 4. Firecrawl MCP Server (Custom)

**Purpose**: Managed web scraping with anti-bot bypass. **One of multiple scraping methods** - not the primary scraper.

**Status**: ✅ Custom MCP server built in `/mcp-servers/firecrawl/`

**Important Note**:
> Firecrawl is **not the sole scraping method**. Lugar uses:
> 1. **httpx + BeautifulSoup** (primary, production)
> 2. **VCR.py cassettes** (testing)
> 3. **Playwright** (manual fixture creation)
> 4. **Firecrawl** (fallback for anti-bot protection)

**Configuration**:

```json
{
  "mcpServers": {
    "lugar-firecrawl": {
      "command": "node",
      "args": ["/Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/firecrawl/dist/index.js"],
      "env": {
        "FIRECRAWL_API_KEY": "fc-65a74ed32bef445fa3f49946eff0703c"
      }
    }
  }
}
```

**Available Tools**:

1. **scrape_url** - Scrape single URL (bypasses anti-bot)
   ```
   Formats: markdown, html, rawHtml, links, screenshot
   Options: onlyMainContent, includeTags, excludeTags, waitFor
   Returns: markdown, html, metadata, links
   ```

2. **scrape_with_extraction** - LLM-powered structured extraction
   ```
   Provide schema: {price: "number", size: "number", bedrooms: "number"}
   Optionally add prompt: "Extract apartment listing details"
   Returns: extracted data matching schema
   ```

3. **crawl_website** - Multi-page crawling
   ```
   WARNING: Uses more credits (1 per page)
   Configure: maxDepth, limit, includePaths, excludePaths
   Returns: array of page data
   ```

4. **check_credits** - View remaining API credits
   ```
   Free tier: 500 credits/month
   Note: Actual check requires dashboard visit
   ```

**Usage Examples**:

✅ **When to Use Firecrawl**:
- Idealista returns 403 Forbidden (DataDome blocking)
- Fotocasa shows CAPTCHA (Geetest)
- Need clean markdown for AI analysis
- Testing scraper logic with structured extraction

❌ **Don't Use When**:
- httpx + BeautifulSoup works fine (save credits)
- Running scheduled scraping (use httpx)
- Building test fixtures (use Playwright or manual DevTools)

**Free Tier Budget**: 500 credits/month → ~100-200 scrapes for problematic listings

**Implementation**: Custom TypeScript MCP server in `/mcp-servers/firecrawl/src/index.ts`

**Documentation**: `/mcp-servers/firecrawl/README.md`

---

## Complete Configuration

**Current `claude_desktop_config.json`** (all 4 servers configured):

```json
{
  "preferences": {
    "quickEntryDictationShortcut": "capslock"
  },
  "mcpServers": {
    "lugar-postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres"],
      "env": {
        "POSTGRES_URL": "postgresql://postgres:password@localhost:5432/lugar"
      }
    },
    "lugar-playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp"],
      "env": {
        "PLAYWRIGHT_HEADLESS": "false"
      }
    },
    "lugar-radar": {
      "command": "node",
      "args": ["/Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/radar/dist/index.js"],
      "env": {
        "RADAR_SECRET_KEY": "prj_test_sk_6a538b9ff434492c6c26bec9a47dcf782b56a0ee"
      }
    },
    "lugar-firecrawl": {
      "command": "node",
      "args": ["/Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/firecrawl/dist/index.js"],
      "env": {
        "FIRECRAWL_API_KEY": "fc-65a74ed32bef445fa3f49946eff0703c"
      }
    }
  }
}
```

**Location**: `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS)

---

## Verification

After configuration (servers already set up):

1. **Restart Claude Desktop** completely (quit and reopen)
2. **Check MCP status**:
   ```
   Ask Claude: "What MCP servers are available?"
   ```

3. **Test each server**:
   ```
   lugar-postgres: "Show me the listings table schema"
   lugar-playwright: "Navigate to google.com and take a screenshot"
   lugar-radar: "Geocode 'Barcelona, Spain'"
   lugar-firecrawl: "Check my remaining Firecrawl credits"
   ```

---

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

2. Verify database exists:
   ```bash
   psql postgresql://postgres:password@localhost:5432/lugar
   ```

3. Create database if missing:
   ```bash
   createdb lugar
   alembic upgrade head
   ```

### Playwright MCP Not Working

**Error**: "Failed to launch browser"

**Solutions**:

1. Install Playwright browsers:
   ```bash
   playwright install chromium
   ```

2. Check Playwright version:
   ```bash
   playwright --version  # Should be 1.42.0+
   ```

3. Clear npx cache:
   ```bash
   npx clear-npx-cache
   ```

### Radar MCP Not Working

**Error**: "RADAR_SECRET_KEY environment variable is required"

**Solutions**:

1. Verify custom MCP server is built:
   ```bash
   ls /Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/radar/dist/index.js
   ```

2. Rebuild if missing:
   ```bash
   cd /Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/radar
   npm install
   npm run build
   ```

3. Check API key in config:
   ```bash
   cat ~/Library/Application\ Support/Claude/claude_desktop_config.json | grep RADAR
   ```

### Firecrawl MCP Not Working

**Error**: "FIRECRAWL_API_KEY environment variable is required"

**Solutions**:

1. Verify custom MCP server is built:
   ```bash
   ls /Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/firecrawl/dist/index.js
   ```

2. Rebuild if missing:
   ```bash
   cd /Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/firecrawl
   npm install
   npm run build
   ```

3. Check API key validity:
   ```bash
   curl https://api.firecrawl.dev/v0/scrape \
     -H "Authorization: Bearer fc-65a74ed32bef445fa3f49946eff0703c" \
     -H "Content-Type: application/json" \
     -d '{"url": "https://google.com"}'
   ```

### MCP Server Not Detected

**Error**: "No MCP servers available"

**Solutions**:

1. Check config file exists:
   ```bash
   cat ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

2. Validate JSON syntax:
   ```bash
   python3 -m json.tool ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

3. Restart Claude Desktop completely (Cmd+Q, reopen)

4. Check Node.js version:
   ```bash
   node --version  # Should be 18+
   ```

---

## Cost Considerations

| Server | Cost | Notes |
|--------|------|-------|
| **postgres** | Free | Local database |
| **playwright** | Free | Local browser |
| **radar** | **Free** (MVP) | 100K/month free tier, Lugar uses ~75K |
| **firecrawl** | **Free** (MVP) | 500 credits/month free tier |

**Production Costs** (if exceeding free tiers):
- Radar: ~$3.50/100K requests (vs $32 for Google Maps)
- Firecrawl: ~$50/1000 credits

**Budget for Lugar MVP**: $0/month (within free tiers)

---

## Development Workflows

### Scraper Development with Multiple Methods

**Primary**: httpx + BeautifulSoup (production)
```
1. Test scraper with httpx
2. If blocked by anti-bot → use Firecrawl MCP as fallback
3. Save successful scrapes as VCR.py cassettes for testing
```

**Fixture Creation**: Playwright MCP (manual)
```
1. "Navigate to Idealista search results page in headed mode"
2. "Wait for page to load, then save HTML to tests/fixtures/"
3. "Extract listing card HTML for unit test fixtures"
```

**Fallback**: Firecrawl MCP (anti-bot bypass)
```
1. "Scrape this Idealista URL with Firecrawl (DataDome is blocking httpx)"
2. "Extract structured data: {price, size, bedrooms, address}"
3. "Save markdown for AI analysis"
```

### Database Queries with Postgres

```
1. "Show me the most recent 10 listings with ai_score >= 70"
2. "Count listings by source (idealista, fotocasa) scraped today"
3. "Find all listings missing coordinates (latitude IS NULL)"
4. "Show distribution of ai_score values to tune notification threshold"
```

### Location Analysis with Radar

```
1. "Geocode all listings missing coordinates (where latitude IS NULL)"
2. "Calculate walking distance from top listing to nearest metro station"
3. "Find all grocery stores within 500m of this apartment"
4. "Get neighborhood name for coordinates (41.3851, 2.1734)"
```

---

## Security Best Practices

1. **Never commit API keys** to git
   - Radar API key in environment variable
   - Firecrawl API key in environment variable
   - MCP config file not in git repository

2. **Use read-only database credentials** for Postgres MCP (optional)
   ```sql
   CREATE ROLE claude_readonly WITH LOGIN PASSWORD 'readonly_pass';
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO claude_readonly;
   ```

3. **Monitor API usage**:
   - Radar: Check dashboard at https://radar.com/dashboard
   - Firecrawl: Check dashboard at https://firecrawl.dev/dashboard

4. **Rotate keys regularly** (every 90 days)

5. **Set budget alerts**:
   - Radar: Set alert at 80K requests/month
   - Firecrawl: Set alert at 400 credits/month

---

## Custom MCP Server Maintenance

### Rebuild Radar MCP

```bash
cd /Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/radar
npm install
npm run build
# Restart Claude Desktop
```

### Rebuild Firecrawl MCP

```bash
cd /Users/jasonpoindexter/Documents/GitHub/lugar/mcp-servers/firecrawl
npm install
npm run build
# Restart Claude Desktop
```

### Update MCP Server Code

1. Edit TypeScript source: `mcp-servers/{radar|firecrawl}/src/index.ts`
2. Rebuild: `npm run build`
3. Restart Claude Desktop
4. Test changes with sample query

---

## Next Steps

After MCP setup (already complete):

1. ✅ All 4 servers configured and ready
2. Test each server with sample queries
3. Integrate into scraper development workflow
4. Monitor API usage (Radar, Firecrawl)
5. Create common query shortcuts/aliases

---

## Resources

**Official MCP Servers**:
- [MCP Documentation](https://modelcontextprotocol.io/)
- [Postgres MCP Server](https://github.com/modelcontextprotocol/servers/tree/main/src/postgres)
- [Playwright MCP Server](https://github.com/microsoft/playwright)

**Custom MCP Servers** (Lugar):
- Radar Maps: `/mcp-servers/radar/README.md`
- Firecrawl: `/mcp-servers/firecrawl/README.md`

**API Documentation**:
- [Radar API Docs](https://radar.com/documentation/api)
- [Firecrawl API Docs](https://docs.firecrawl.dev/)
- [Playwright API](https://playwright.dev/docs/api/class-playwright)

**Lugar Guides**:
- [Testing Best Practices](./08-testing-best-practices.md) - Anti-bot workarounds
- [Adding Scrapers](./03-adding-scrapers.md) - Scraper development patterns
- [Project Structure](./02-project-structure.md) - Codebase organization

---

**Last Updated**: 2025-10-26
**Status**: ✅ All 4 MCP Servers Configured and Operational
