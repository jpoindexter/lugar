# Lugar MCP Servers

Custom Model Context Protocol (MCP) servers for Lugar development.

## Overview

This directory contains 2 custom-built MCP servers that extend Claude Code's capabilities:

1. **radar** - Radar Maps API integration (geocoding, distance, places)
2. **firecrawl** - Firecrawl web scraping API (anti-bot bypass)

## Status

✅ **Both servers are built and configured** in Claude Desktop

## Quick Start

### Build All Servers

```bash
# Radar Maps MCP
cd mcp-servers/radar
npm install
npm run build

# Firecrawl MCP
cd ../firecrawl
npm install
npm run build
```

### Verify Installation

```bash
# Check build artifacts exist
ls radar/dist/index.js
ls firecrawl/dist/index.js
```

### Restart Claude Desktop

After building, restart Claude Desktop completely to load the MCP servers.

## Server Details

### Radar Maps MCP

**Purpose**: Location services for apartment hunting

**Tools**:
- `geocode_forward` - Address → Coordinates
- `geocode_reverse` - Coordinates → Address
- `calculate_distance` - Distance between two points
- `search_nearby_places` - Find nearby amenities

**Cost**: FREE (100K requests/month, Lugar uses ~75K)

**Documentation**: `radar/README.md`

---

### Firecrawl MCP

**Purpose**: Web scraping with anti-bot bypass (fallback method)

**Tools**:
- `scrape_url` - Single page scraping
- `scrape_with_extraction` - LLM-powered data extraction
- `crawl_website` - Multi-page crawling
- `check_credits` - View remaining credits

**Cost**: FREE (500 credits/month)

**Documentation**: `firecrawl/README.md`

**Important**: Firecrawl is ONE of multiple scraping methods. Primary method is httpx + BeautifulSoup.

---

## Configuration

All MCP servers are configured in:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`

Example configuration:

```json
{
  "mcpServers": {
    "lugar-radar": {
      "command": "node",
      "args": ["/path/to/lugar/mcp-servers/radar/dist/index.js"],
      "env": {
        "RADAR_SECRET_KEY": "prj_test_sk_..."
      }
    },
    "lugar-firecrawl": {
      "command": "node",
      "args": ["/path/to/lugar/mcp-servers/firecrawl/dist/index.js"],
      "env": {
        "FIRECRAWL_API_KEY": "fc-..."
      }
    }
  }
}
```

## Development

### Project Structure

```
mcp-servers/
├── radar/
│   ├── src/
│   │   └── index.ts         # Radar MCP server implementation
│   ├── dist/                # Compiled JavaScript (gitignored)
│   ├── package.json
│   ├── tsconfig.json
│   └── README.md
├── firecrawl/
│   ├── src/
│   │   └── index.ts         # Firecrawl MCP server implementation
│   ├── dist/                # Compiled JavaScript (gitignored)
│   ├── package.json
│   ├── tsconfig.json
│   └── README.md
└── README.md                # This file
```

### Making Changes

1. Edit TypeScript source: `{radar|firecrawl}/src/index.ts`
2. Rebuild: `npm run build`
3. Restart Claude Desktop
4. Test with sample query

### Adding New Tools

To add a new tool to an MCP server:

1. Edit `src/index.ts`
2. Add tool definition to `ListToolsRequestSchema` handler
3. Add tool implementation to `CallToolRequestSchema` handler
4. Rebuild and test

Example:

```typescript
// In ListToolsRequestSchema handler
{
  name: "new_tool",
  description: "What this tool does",
  inputSchema: {
    type: "object",
    properties: {
      param1: { type: "string", description: "..." }
    },
    required: ["param1"]
  }
}

// In CallToolRequestSchema handler
case "new_tool": {
  const { param1 } = request.params.arguments;
  // Implementation
  return { content: [{ type: "text", text: result }] };
}
```

## Security

**API Keys**: Stored in Claude Desktop config (not in git)

**Protected Files** (gitignored):
- `node_modules/`
- `dist/`
- `.env` files

**Never commit**:
- Radar API keys
- Firecrawl API keys
- Compiled `dist/` folders

## Troubleshooting

### Server Not Loading

1. Check build artifacts exist:
   ```bash
   ls radar/dist/index.js
   ls firecrawl/dist/index.js
   ```

2. Rebuild if missing:
   ```bash
   cd radar && npm run build
   cd ../firecrawl && npm run build
   ```

3. Restart Claude Desktop completely

### TypeScript Compilation Errors

```bash
# Clear node_modules and reinstall
cd radar
rm -rf node_modules package-lock.json
npm install
npm run build
```

### API Key Errors

Check config file has correct environment variables:

```bash
cat ~/Library/Application\ Support/Claude/claude_desktop_config.json | jq '.mcpServers'
```

## Resources

- [MCP Documentation](https://modelcontextprotocol.io/)
- [Radar API Docs](https://radar.com/documentation/api)
- [Firecrawl API Docs](https://docs.firecrawl.dev/)
- [Lugar MCP Setup Guide](../docs/04-development/07-mcp-setup.md)

---

**Last Updated**: 2025-10-26
**Status**: ✅ Both MCP Servers Operational
