# Lugar

**AI-Powered Barcelona Apartment Finder**

Lugar automatically monitors apartment listing sites in Barcelona, uses AI to intelligently filter matches based on your preferences, and sends instant notifications via Telegram.

---

## Quick Start

Get Lugar running in 5 minutes with Docker:

```bash
# Clone and configure
git clone https://github.com/jpoindexter/lugar.git
cd lugar
cp .env.example .env
# Edit .env with your Telegram credentials

# Start with Docker
docker-compose up -d

# Check it's working
docker-compose logs -f
```

See [Quick Start Guide](./docs/01-getting-started/01-quick-start.md) for detailed instructions.

---

## Features

- 🤖 **Automated Scraping** - Monitors Idealista and Fotocasa every 15 minutes
- 🧠 **AI Filtering** - Claude AI understands preferences like "quiet street" and "good natural light"
- 📱 **Telegram Notifications** - Instant alerts to group chat with photos and details
- 🎯 **Smart Matching** - Scores apartments 0-100 based on your criteria
- ⏸️ **Pause/Resume** - Control notifications with simple commands
- 📊 **Status Tracking** - See what's been found and when

---

## What Makes Lugar Different?

Most apartment scrapers just check price and size. **Lugar uses AI** to understand nuanced preferences:

- ❌ "Apartments under €1200" (basic)
- ✅ "Quiet street away from nightlife, close to metro, good natural light, well-maintained building" (Lugar)

The AI analyzes each listing's description, photos, location, and features to score how well it matches your needs.

---

## Architecture

```
Scrapers (Python) → AI Filter (Claude) → Database (PostgreSQL) → Telegram Bot
       ↓                                                              ↓
   Idealista                                                    You + Wife
   Fotocasa                                                  (Group Chat)
```

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy
- **Database**: PostgreSQL 14+
- **AI**: Claude API (Haiku tier for cost efficiency)
- **Notifications**: Telegram Bot API
- **Scheduling**: APScheduler for periodic scraping

See [Architecture Documentation](./docs/02-architecture/README.md) for details.

---

## Documentation

📚 **[Complete Documentation](./docs/README.md)**

### Getting Started

- [Quick Start](./docs/01-getting-started/01-quick-start.md) - Get running in 5 minutes
- [Installation](./docs/01-getting-started/02-installation.md) - Detailed setup guide
- [Configuration](./docs/01-getting-started/03-configuration.md) - Customize your search

### Core Concepts

- [System Architecture](./docs/02-architecture/01-system-overview.md)
- [How AI Filtering Works](./docs/03-features/02-ai-agents.md)
- [Telegram Bot Commands](./docs/06-api-reference/02-telegram-commands.md)

### Development

- [Project Structure](./docs/04-development/02-project-structure.md)
- [Adding New Scrapers](./docs/04-development/03-adding-scrapers.md)
- [Testing Guide](./docs/04-development/04-testing.md)

### Deployment

- [Docker Deployment](./docs/05-deployment/01-docker.md)
- [Railway Setup](./docs/05-deployment/02-railway.md)
- [Environment Variables](./docs/05-deployment/04-environment-variables.md)

---

## Requirements

- **Python** 3.11+
- **PostgreSQL** 14+
- **Telegram Account** (for notifications)
- **Claude API Key** (free tier works)

Or just use **Docker Compose** (all dependencies included).

---

## Configuration

### 1. Telegram Bot Setup

```bash
# Message @BotFather on Telegram
/newbot
# Follow prompts, get your token

# Create a group with your wife, add the bot
# Use @RawDataBot to get the chat ID
```

See [Telegram Setup Guide](./docs/07-guides/01-telegram-setup.md) for detailed steps.

### 2. Configure Search Preferences

Edit `config/preferences.json`:

```json
{
  "criteria": {
    "price": {"min": 800, "max": 1400},
    "size": {"min": 50, "max": 80},
    "neighborhoods": ["Eixample", "Gràcia", "Sant Antoni"],
    "must_have": ["elevator", "balcony"]
  },
  "ai_preferences": {
    "location": "Quiet street, close to metro, walkable to center",
    "building": "Well-maintained, good natural light",
    "deal_breakers": "No ground floor, avoid noisy main roads"
  }
}
```

See [Configuration Guide](./docs/01-getting-started/03-configuration.md) for all options.

### 3. Environment Variables

Create `.env` from template:

```bash
cp .env.example .env
```

Required variables:

```bash
DATABASE_URL=postgresql://user:password@localhost:5432/lugar
TELEGRAM_BOT_TOKEN=123456789:ABCdef...
TELEGRAM_CHAT_ID=-1001234567890
ANTHROPIC_API_KEY=sk-ant-...
```

---

## Usage

### Docker (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Manual

```bash
# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start scraper (runs continuously)
python -m src.scheduler

# In another terminal, start Telegram bot
python -m src.telegram.bot
```

### Telegram Commands

```bash
/start - Initialize bot
/status - Show system status
/pause - Pause notifications
/resume - Resume notifications
/help - List all commands
```

---

## How It Works

1. **Scraping**: Every 15 minutes, Lugar checks Idealista and Fotocasa for new listings
2. **Filtering**: Hard filters (price, size) eliminate obvious mismatches
3. **AI Analysis**: Claude scores remaining listings 0-100 based on your preferences
4. **Notification**: Listings scoring ≥70 trigger Telegram notifications with:
   - Photo
   - Key details (price, size, location, features)
   - AI reasoning (why it matched)
   - Direct link to listing
5. **Tracking**: Each listing notified only once, marked as "seen"

---

## Cost

**Free Tier Usage**:

- Scraping: Free
- Database: Free (PostgreSQL locally or Railway free tier)
- Telegram: Free
- AI: ~$5-15/month (Claude Haiku, depends on volume)

**Typical Monthly Cost**: $5-15 (AI API only)

---

## Development

### Local Setup

```bash
# Clone repo
git clone https://github.com/jpoindexter/lugar.git
cd lugar

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up database
createdb lugar
alembic upgrade head

# Run tests
pytest
```

See [Development Guide](./docs/04-development/01-local-setup.md) for more.

### Project Structure

```
lugar/
├── src/
│   ├── scrapers/        # Listing scrapers (Idealista, Fotocasa)
│   ├── ai/              # AI filtering logic
│   ├── telegram/        # Telegram bot
│   ├── database.py      # Database models
│   ├── config.py        # Configuration loader
│   └── scheduler.py     # Scraping scheduler
├── config/              # Configuration files
├── migrations/          # Database migrations
├── tests/               # Test suite
├── docs/                # Documentation
├── docker-compose.yml   # Docker setup
└── requirements.txt     # Python dependencies
```

---

## Extending Lugar

### Add a New Listing Source

```python
# src/scrapers/habitaclia.py
from src.scrapers.base import BaseScraper

class HabitacliaScraper(BaseScraper):
    def scrape(self) -> List[Dict]:
        # Implement scraping logic
        pass
```

See [Adding Scrapers Guide](./docs/04-development/03-adding-scrapers.md).

### Customize AI Filtering

Edit `config/preferences.json` to tune AI behavior:

```json
{
  "ai_preferences": {
    "location": "Your specific preferences here"
  }
}
```

See [Customizing AI Filters](./docs/07-guides/03-customizing-ai-filters.md).

---

## Troubleshooting

### Bot Not Responding

```bash
# Check bot is running
docker-compose logs telegram-bot

# Verify token is correct
curl https://api.telegram.org/bot<YOUR_TOKEN>/getMe
```

### No Listings Found

```bash
# Manually trigger scrape
docker-compose exec api python -m src.scrapers.idealista

# Check logs
docker-compose logs scraper-worker
```

### Database Connection Error

```bash
# Ensure PostgreSQL is running
docker-compose ps

# Reset database
docker-compose down -v
docker-compose up -d
```

More help: [Troubleshooting Guide](./docs/01-getting-started/01-quick-start.md#troubleshooting)

---

## Roadmap

**MVP (Current)**:

- ✅ Scrape Idealista and Fotocasa
- ✅ AI filtering with Claude
- ✅ Telegram notifications
- ✅ Basic commands

**v2.0 (Future)**:

- [ ] Web dashboard for browsing listings
- [ ] Chat interface with AI
- [ ] Price prediction model
- [ ] More listing sources
- [ ] Email notifications option
- [ ] Advanced analytics

---

## Contributing

Lugar is a personal project but contributions are welcome!

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

See [Code Standards](./docs/04-development/05-code-standards.md) for guidelines.

---

## License

MIT License - See [LICENSE](./LICENSE) file

---

## Acknowledgments

- Built with [Claude](https://claude.ai) AI assistance
- Inspired by the challenges of apartment hunting in Barcelona
- Thanks to Idealista and Fotocasa for making their data accessible

---

## Support

- 📖 [Documentation](./docs/README.md)
- 🐛 [Report Issues](https://github.com/jpoindexter/lugar/issues)
- 💬 [Discussions](https://github.com/jpoindexter/lugar/discussions)

---

**Built with ❤️ for apartment hunters in Barcelona**

[Get Started →](./docs/01-getting-started/01-quick-start.md)
