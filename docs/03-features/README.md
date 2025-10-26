# Features

Overview of Lugar's key features.

## Core Features

### 1. Multi-Source Scraping

Automatically monitor multiple apartment listing sites:

- **Idealista** - Largest property portal in Spain
- **Fotocasa** - Popular alternative listing site
- **Extensible** - Easy to add new sources

See: [Scrapers Documentation](./01-scrapers.md)

### 2. AI-Powered Filtering

Intelligent filtering that understands natural language:

- "Must have a balcony or terrace"
- "Prefer quiet streets away from main roads"
- "Close to metro stations"

AI assigns scores (0-100) to each listing based on your criteria.

See: [AI Agents Documentation](./02-ai-agents.md)

### 3. Instant Telegram Notifications

Get notified immediately when matching listings appear:

- Rich formatted messages with all key details
- Photos from listings
- Direct links to listing pages
- Interactive commands (`/pause`, `/resume`, `/status`)

See: [Telegram Bot Documentation](./03-telegram-bot.md)

### 4. Smart Deduplication

Automatically detects and filters out:

- Duplicate listings across sites
- Re-posted listings
- Updated listings (shows what changed)

### 5. Historical Tracking

Track listings over time:

- Price changes
- Days on market
- When first seen
- Notification history

## Planned Features

### Web Dashboard (Future)

- Browse all listings in one place
- Filter and sort by any criteria
- Save favorites
- Mark as viewed
- Compare listings side-by-side

See: [Web Dashboard Documentation](./04-web-dashboard.md)

### Price Prediction (Future)

ML model to predict:

- Fair market price for listing
- Likelihood of price drops
- Negotiation potential

### Neighborhood Intelligence (Future)

Augment listings with:

- Walk scores
- Metro accessibility
- Nearby amenities (parks, supermarkets, etc.)
- Noise levels
- Safety ratings

## Feature Comparison

| Feature | MVP | Future |
|---------|-----|--------|
| Multi-source scraping | ✅ | ✅ |
| AI filtering | ✅ | ✅ |
| Telegram notifications | ✅ | ✅ |
| Deduplication | ✅ | ✅ |
| Historical tracking | ✅ | ✅ |
| Web dashboard | ❌ | ✅ |
| Price prediction | ❌ | ✅ |
| Neighborhood intel | ❌ | ✅ |
| Email notifications | ❌ | ✅ |
| Mobile app | ❌ | Maybe |

## Next Steps

- [Scrapers Documentation](./01-scrapers.md)
- [AI Agents Documentation](./02-ai-agents.md)
- [Telegram Bot Documentation](./03-telegram-bot.md)
