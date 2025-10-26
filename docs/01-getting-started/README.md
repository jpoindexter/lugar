# Getting Started with Lugar

This section will help you get Lugar up and running quickly.

## Prerequisites

Before you begin, ensure you have:

- **Node.js** 18+ and npm/pnpm
- **Python** 3.11+
- **PostgreSQL** 14+ (or Docker)
- **Redis** 7+ (or Docker)
- **Telegram Account** (for notifications)

## Installation Paths

Choose your installation method:

### Quick Start (Recommended)

Best for: Getting up and running in 5 minutes with Docker

→ [Quick Start Guide](./01-quick-start.md)

### Manual Installation

Best for: Development or custom setups

→ [Installation Guide](./02-installation.md)

## Configuration

Once installed, you'll need to configure:

- Apartment search preferences
- Telegram bot credentials
- AI API keys
- Database connection

→ [Configuration Guide](./03-configuration.md)

## What's Next?

After setup, you can:

1. **Explore the Web Dashboard** - Browse and manage listings
2. **Configure Telegram Bot** - Set up group notifications
3. **Customize AI Filters** - Tune what apartments match your needs
4. **Add Listing Sources** - Extend beyond Idealista and Fotocasa

## Need Help?

Common issues and solutions:

- **Can't connect to database?** Check PostgreSQL is running
- **Scraper not finding listings?** Verify site structure hasn't changed
- **Telegram not sending?** Confirm bot token and chat ID

See [Troubleshooting](#troubleshooting) below for detailed help.

---

Continue to: [Quick Start →](./01-quick-start.md)

## macOS Setup (Homebrew)

For macOS users, we recommend the Homebrew setup path:

1. [Homebrew Setup Guide](02a-homebrew-setup.md) - Complete Homebrew installation
2. [Quick Start](01-quick-start.md) - Get started quickly

**Benefits**:
- No Docker required
- Native performance
- Easy service management with `brew services`
- LM Studio integration (free local AI)
