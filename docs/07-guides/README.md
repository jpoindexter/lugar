# User Guides

Step-by-step guides for using Lugar.

## Getting Started

New to Lugar? Start here:

1. **[Telegram Bot Setup](./01-telegram-setup.md)** ⭐ START HERE
   - Create your bot with @BotFather
   - Set up group chat with your wife
   - Get chat ID and configure Lugar

2. **[Customizing Search Criteria](./03-customizing-ai-filters.md)**
   - Edit `config/preferences.json`
   - Set price range, size, neighborhoods
   - Add natural language filters

3. **[Adding Listing Sources](./02-adding-listing-sources.md)**
   - Enable/disable scrapers
   - Add new listing sites
   - Configure scraping behavior

## Guides

### For Users

- **[Telegram Bot Setup](./01-telegram-setup.md)** - Set up notifications
- **[Customizing AI Filters](./03-customizing-ai-filters.md)** - Tune your criteria
- **Using the Bot** - See [Telegram Bot Docs](../03-features/03-telegram-bot.md)

### For Developers

- **[Adding Listing Sources](./02-adding-listing-sources.md)** - Add new scrapers
- **[Local Development](../04-development/01-local-setup.md)** - Set up dev environment
- **[Adding Scrapers](../04-development/03-adding-scrapers.md)** - Extend scraper system

## Common Tasks

### Change Search Criteria

Edit `config/preferences.json`:

```bash
nano config/preferences.json
# Make changes
docker-compose restart app  # If using Docker
```

### Pause Notifications Temporarily

Via Telegram:

```
/pause 2h
```

### View Recent Matches

Via Telegram:

```
/recent 10
```

### Add a New Listing Source

See: [Adding Listing Sources](./02-adding-listing-sources.md)

## Next Steps

- **Start here:** [Telegram Bot Setup](./01-telegram-setup.md)
- **Then:** [Customizing AI Filters](./03-customizing-ai-filters.md)
- **Advanced:** [Adding Listing Sources](./02-adding-listing-sources.md)
