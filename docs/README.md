# Lugar Documentation

**AI-Powered Barcelona Apartment Finder**

Welcome to the Lugar documentation. This guide will help you understand, set up, and extend Lugar for your apartment hunting needs.

## What is Lugar?

Lugar (Spanish for "place") is an intelligent apartment finder that monitors multiple listing sites in Barcelona, uses AI to analyze and filter apartments based on your preferences, and sends instant notifications via Telegram.

## Documentation Structure

### [01. Getting Started](./01-getting-started/README.md)

Quick start guides, installation instructions, and initial configuration.

- [Quick Start](./01-getting-started/01-quick-start.md) - Get up and running in 5 minutes
- [Installation](./01-getting-started/02-installation.md) - Detailed setup instructions
- [Configuration](./01-getting-started/03-configuration.md) - Environment variables and settings

### [02. Architecture](./02-architecture/README.md)

System design, technology choices, and how everything fits together.

- [System Overview](./02-architecture/01-system-overview.md) - High-level architecture
- [Tech Stack](./02-architecture/02-tech-stack.md) - Technologies and rationale
- [Data Flow](./02-architecture/03-data-flow.md) - How data moves through the system
- [Database Schema](./02-architecture/04-database-schema.md) - Data models and relationships

### [03. Features](./03-features/README.md)

Deep dives into each major feature and how to use them.

- [Scrapers](./03-features/01-scrapers.md) - Multi-source listing collection
- [AI Agents](./03-features/02-ai-agents.md) - Smart filtering and analysis
- [Telegram Bot](./03-features/03-telegram-bot.md) - Instant notifications and commands
- [Web Dashboard](./03-features/04-web-dashboard.md) - Browse and manage listings
- [MCP Integration](./03-features/05-mcp-integration.md) - Model Context Protocol

### [04. Development](./04-development/README.md)

Guides for developers extending or contributing to Lugar.

- [Local Setup](./04-development/01-local-setup.md) - Development environment
- [Project Structure](./04-development/02-project-structure.md) - Codebase organization
- [Adding Scrapers](./04-development/03-adding-scrapers.md) - Create new listing sources
- [Testing](./04-development/04-testing.md) - 3-layer testing strategy (Unit → Integration → E2E)
- [Code Standards](./04-development/05-code-standards.md) - Style guide and best practices
- [Testing Best Practices](./04-development/08-testing-best-practices.md) - Advanced testing patterns

### [05. Deployment](./05-deployment/README.md)

Production deployment guides for various platforms.

- [Docker](./05-deployment/01-docker.md) - Container-based deployment
- [Railway](./05-deployment/02-railway.md) - Deploy to Railway.app
- [Render](./05-deployment/03-render.md) - Deploy to Render.com
- [Environment Variables](./05-deployment/04-environment-variables.md) - Production config

### [06. API Reference](./06-api-reference/README.md)

Complete API documentation for integrations.

- [REST API](./06-api-reference/01-rest-api.md) - FastAPI endpoints
- [Telegram Commands](./06-api-reference/02-telegram-commands.md) - Bot command reference
- [Webhooks](./06-api-reference/03-webhooks.md) - Event notifications

### [07. Guides](./07-guides/README.md)

Step-by-step tutorials for common tasks.

- [Telegram Setup](./07-guides/01-telegram-setup.md) - Create and configure bot
- [Adding Listing Sources](./07-guides/02-adding-listing-sources.md) - Extend scrapers
- [Customizing AI Filters](./07-guides/03-customizing-ai-filters.md) - Tune AI behavior

## Quick Links

- [Project README](../README.md)
- [CLAUDE.md - AI Assistant Guide](../CLAUDE.md)
- [Contributing Guidelines](./04-development/05-code-standards.md)
- [Issue Tracker](https://github.com/jpoindexter/lugar/issues)

## Need Help?

- Check the [Troubleshooting Guide](./01-getting-started/01-quick-start.md#troubleshooting)
- Review [Common Issues](./04-development/04-testing.md#debugging)
- Open an issue on GitHub

---

**Version**: 1.0.0
**Last Updated**: 2025-10-26
