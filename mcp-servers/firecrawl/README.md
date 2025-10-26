# Firecrawl MCP Server

Custom MCP server for Firecrawl API - ONE of multiple scraping methods for Lugar.

## Important Note

**Firecrawl is not the sole scraping method.** Lugar uses multiple approaches:
1. **httpx + BeautifulSoup** (primary, production)
2. **VCR.py cassettes** (testing)
3. **Playwright** (manual fixture creation)
4. **Firecrawl** (fallback for anti-bot protection)

Use Firecrawl when other methods fail due to DataDome/Geetest protection.

## Features

- **Single Page Scraping**: Bypass anti-bot protection, get clean markdown/HTML
- **Structured Extraction**: LLM-powered data extraction with schemas
- **Website Crawling**: Multi-page scraping (use sparingly, costs credits)
- **Screenshot Capture**: Visual verification of pages

## Installation

```bash
cd mcp-servers/firecrawl
npm install
npm run build
```

## Usage

### Available Tools

1. **scrape_url** - Scrape a single URL
   ```
   Returns: markdown, HTML, metadata, links
   Use when: httpx scraping blocked by anti-bot
   ```

2. **scrape_with_extraction** - Extract structured data
   ```
   Provide schema: {price: "number", size: "number", bedrooms: "number"}
   LLM extracts matching data from page
   ```

3. **crawl_website** - Crawl multiple pages
   ```
   WARNING: Uses more credits
   Configure: maxDepth, limit, includePaths, excludePaths
   ```

4. **check_credits** - View remaining API credits
   ```
   Free tier: 500 credits/month
   ```

## Configuration

Set environment variable in Claude Desktop config:

```json
{
  "mcpServers": {
    "firecrawl": {
      "command": "node",
      "args": ["/path/to/lugar/mcp-servers/firecrawl/dist/index.js"],
      "env": {
        "FIRECRAWL_API_KEY": "fc-65a74ed32bef445fa3f49946eff0703c"
      }
    }
  }
}
```

## API Costs

- **Free Tier**: 500 credits/month
- **Scrape**: 1 credit per page
- **Crawl**: 1 credit per page crawled
- **Extract**: 1 credit + LLM costs

**Budget for Lugar**: ~100-200 scrapes/month for problematic listings

## When to Use Firecrawl

✅ **Use when:**
- Idealista returns 403 Forbidden (DataDome)
- Fotocasa shows CAPTCHA (Geetest)
- Need structured data extraction
- Testing scraper logic with clean data

❌ **Don't use when:**
- httpx + BeautifulSoup works fine
- Running scheduled scraping (use httpx)
- Building test fixtures (use Playwright or manual DevTools)

## Documentation

- [Firecrawl Docs](https://docs.firecrawl.dev/)
- [Lugar Scraping Guide](../../docs/04-development/03-adding-scrapers.md)
- [Testing Best Practices](../../docs/04-development/08-testing-best-practices.md)
