#!/usr/bin/env node

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
// @ts-ignore - firecrawl-js types not properly exported
import FirecrawlApp from "@mendable/firecrawl-js";

const FIRECRAWL_API_KEY = process.env.FIRECRAWL_API_KEY;

if (!FIRECRAWL_API_KEY) {
  console.error("Error: FIRECRAWL_API_KEY environment variable is required");
  process.exit(1);
}

const firecrawl = new FirecrawlApp({ apiKey: FIRECRAWL_API_KEY });

const server = new Server(
  {
    name: "firecrawl-server",
    version: "0.1.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "scrape_url",
        description:
          "Scrape a single URL using Firecrawl (bypasses anti-bot protection). Returns markdown content, metadata, and structured data. NOTE: This is ONE of multiple scraping methods - use when httpx + BeautifulSoup fails due to anti-bot protection.",
        inputSchema: {
          type: "object",
          properties: {
            url: {
              type: "string",
              description: "The URL to scrape",
            },
            formats: {
              type: "array",
              items: {
                type: "string",
                enum: ["markdown", "html", "rawHtml", "links", "screenshot"],
              },
              description: "Output formats (default: ['markdown', 'html'])",
              default: ["markdown", "html"],
            },
            onlyMainContent: {
              type: "boolean",
              description: "Extract only main content, removing headers/footers/nav (default: true)",
              default: true,
            },
            includeTags: {
              type: "array",
              items: { type: "string" },
              description: "CSS selectors to include (e.g., ['.listing-card', '.price'])",
            },
            excludeTags: {
              type: "array",
              items: { type: "string" },
              description: "CSS selectors to exclude (e.g., ['.advertisement', '.popup'])",
            },
            waitFor: {
              type: "number",
              description: "Wait time in milliseconds before scraping (for JS rendering)",
            },
          },
          required: ["url"],
        },
      },
      {
        name: "scrape_with_extraction",
        description:
          "Scrape a URL and extract structured data using a schema. Ideal for extracting apartment listing data (price, size, features, etc.). Uses LLM-powered extraction.",
        inputSchema: {
          type: "object",
          properties: {
            url: {
              type: "string",
              description: "The URL to scrape",
            },
            schema: {
              type: "object",
              description:
                "JSON schema defining the data structure to extract (e.g., {price: 'number', size: 'number', bedrooms: 'number'})",
            },
            prompt: {
              type: "string",
              description:
                "Optional prompt to guide extraction (e.g., 'Extract apartment listing details')",
            },
          },
          required: ["url", "schema"],
        },
      },
      {
        name: "crawl_website",
        description:
          "Crawl multiple pages from a website (follows links). Useful for scraping entire apartment listing sites. WARNING: Uses more credits - prefer single scrapes when possible.",
        inputSchema: {
          type: "object",
          properties: {
            url: {
              type: "string",
              description: "Starting URL to crawl",
            },
            maxDepth: {
              type: "number",
              description: "Maximum crawl depth (default: 2)",
              default: 2,
            },
            limit: {
              type: "number",
              description: "Maximum number of pages to crawl (default: 10)",
              default: 10,
            },
            includePaths: {
              type: "array",
              items: { type: "string" },
              description: "URL patterns to include (e.g., ['/apartments/*', '/listing/*'])",
            },
            excludePaths: {
              type: "array",
              items: { type: "string" },
              description: "URL patterns to exclude (e.g., ['/login', '/account/*'])",
            },
          },
          required: ["url"],
        },
      },
      {
        name: "check_credits",
        description: "Check remaining Firecrawl API credits (free tier: 500/month)",
        inputSchema: {
          type: "object",
          properties: {},
        },
      },
    ],
  };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  try {
    switch (request.params.name) {
      case "scrape_url": {
        const {
          url,
          formats = ["markdown", "html"],
          onlyMainContent = true,
          includeTags,
          excludeTags,
          waitFor,
        } = request.params.arguments as any;

        const scrapeParams: any = {
          formats,
          onlyMainContent,
        };

        if (includeTags) scrapeParams.includeTags = includeTags;
        if (excludeTags) scrapeParams.excludeTags = excludeTags;
        if (waitFor) scrapeParams.waitFor = waitFor;

        const result = await firecrawl.scrapeUrl(url, scrapeParams);

        if (!result.success) {
          return {
            content: [
              {
                type: "text",
                text: `Scrape failed: ${result.error || "Unknown error"}`,
              },
            ],
            isError: true,
          };
        }

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  url: result.url,
                  markdown: result.markdown?.substring(0, 5000), // Truncate for readability
                  html: result.html?.substring(0, 2000),
                  metadata: result.metadata,
                  links: result.links?.slice(0, 20),
                  warning: result.warning,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "scrape_with_extraction": {
        const { url, schema, prompt } = request.params.arguments as {
          url: string;
          schema: object;
          prompt?: string;
        };

        const extractParams: any = {
          formats: ["extract"],
          extract: {
            schema,
          },
        };

        if (prompt) extractParams.extract.prompt = prompt;

        const result = await firecrawl.scrapeUrl(url, extractParams);

        if (!result.success) {
          return {
            content: [
              {
                type: "text",
                text: `Extraction failed: ${result.error || "Unknown error"}`,
              },
            ],
            isError: true,
          };
        }

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  url: result.url,
                  extractedData: result.extract,
                  metadata: result.metadata,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "crawl_website": {
        const { url, maxDepth = 2, limit = 10, includePaths, excludePaths } = request.params
          .arguments as any;

        const crawlParams: any = {
          maxDepth,
          limit,
        };

        if (includePaths) crawlParams.includePaths = includePaths;
        if (excludePaths) crawlParams.excludePaths = excludePaths;

        const result = await firecrawl.crawlUrl(url, crawlParams);

        if (!result.success) {
          return {
            content: [
              {
                type: "text",
                text: `Crawl failed: ${result.error || "Unknown error"}`,
              },
            ],
            isError: true,
          };
        }

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  total_pages: result.data?.length || 0,
                  pages: result.data?.slice(0, 5).map((page: any) => ({
                    url: page.url,
                    title: page.metadata?.title,
                    markdown_preview: page.markdown?.substring(0, 200),
                  })),
                  warning: "Only showing first 5 pages. Full data available in result.data",
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "check_credits": {
        // Note: Firecrawl API doesn't have a built-in credits check endpoint
        // This is a placeholder - actual implementation would track usage
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  message: "Credit checking not available via API",
                  recommendation: "Check dashboard at https://firecrawl.dev/dashboard",
                  free_tier: "500 credits/month",
                },
                null,
                2
              ),
            },
          ],
        };
      }

      default:
        throw new Error(`Unknown tool: ${request.params.name}`);
    }
  } catch (error: any) {
    return {
      content: [
        {
          type: "text",
          text: `Error: ${error.message}\nStack: ${error.stack}`,
        },
      ],
      isError: true,
    };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Firecrawl MCP server running on stdio");
}

main().catch((error) => {
  console.error("Fatal error in main():", error);
  process.exit(1);
});
