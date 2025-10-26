# Quick Start Guide

Get Lugar running in 5 minutes using Docker Compose.

## Step 1: Clone and Setup

```bash
# Clone the repository
git clone https://github.com/jpoindexter/lugar.git
cd lugar

# Copy environment template
cp .env.example .env
```

## Step 2: Configure Essentials

Edit `.env` with your Telegram credentials:

```bash
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# AI Configuration (optional for testing)
ANTHROPIC_API_KEY=your_claude_key_here  # or leave blank to use mock
```

**Get Telegram Credentials:**

1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Send `/newbot` and follow prompts
3. Copy the bot token
4. Create a group, add the bot
5. Use [@RawDataBot](https://t.me/rawdatabot) to get chat ID

See [Telegram Setup Guide](../07-guides/01-telegram-setup.md) for detailed instructions.

## Step 3: Start Services

```bash
# Start all services with Docker Compose
docker-compose up -d

# Check logs
docker-compose logs -f
```

This starts:

- **PostgreSQL** database (port 5432)
- **Redis** cache (port 6379)
- **API** backend (port 8000)
- **Web** dashboard (port 3000)
- **Telegram Bot** service
- **Scraper** worker

## Step 4: Access Lugar

Open your browser to:

**Web Dashboard**: <http://localhost:3000>

Default view shows:

- Recent listings
- Active filters
- Saved favorites

## Step 5: Test Telegram Notifications

In your Telegram group, send:

```
/ping
```

Bot should respond: ✅ Lugar is active

Try:

```
/search
```

Bot triggers a manual search and sends any new listings found.

## Step 6: Verify Setup (Optional)

Run the test suite to ensure everything is properly configured:

```bash
# Run all unit tests (fast, ~2s)
docker-compose --profile test run test-runner pytest -m unit -v

# Or run full test suite with coverage
docker-compose --profile test up --abort-on-container-exit

# Cleanup
docker-compose --profile test down -v
```

**Expected output**: All tests should pass. If any fail, check:
- Database connection (postgres service running)
- Environment variables (.env file configured)
- Dependencies installed (requirements.txt)

## What Happens Next?

Lugar now:

1. **Scrapes** Idealista and Fotocasa every 15 minutes
2. **Analyzes** listings with AI
3. **Filters** based on your preferences
4. **Notifies** via Telegram when matches are found

## Customizing Your Search

### Set Your Preferences

In the web dashboard or via Telegram:

```
/setcriteria
Max Price: 1200
Min Size: 50
Neighborhoods: Eixample, Gràcia, Sant Antoni
Must Have: Balcony, Elevator
```

### AI Filtering

Lugar understands natural language:

```
"Quiet street, not ground floor, close to metro"
"Modern building, lots of natural light"
"Pet-friendly, near parks"
```

Set these in Web Dashboard → Settings → AI Preferences

## Next Steps

- [Configure Advanced Options](./03-configuration.md)
- [Customize AI Filters](../07-guides/03-customizing-ai-filters.md)
- [Add More Listing Sources](../07-guides/02-adding-listing-sources.md)
- [Deploy to Cloud](../05-deployment/02-railway.md)

## Troubleshooting

### Bot Not Responding

**Check bot is running:**

```bash
docker-compose logs telegram-bot
```

**Verify credentials:**

```bash
# Test bot token
curl https://api.telegram.org/bot<YOUR_TOKEN>/getMe
```

### No Listings Found

**Manually trigger scrape:**

```bash
docker-compose exec api python -m scripts.test_scraper
```

**Check scraper logs:**

```bash
docker-compose logs scraper-worker
```

### Database Connection Error

**Ensure PostgreSQL is running:**

```bash
docker-compose ps
```

**Reset database:**

```bash
docker-compose down -v
docker-compose up -d
```

### Port Already in Use

**Change ports in docker-compose.yml:**

```yaml
web:
  ports:
    - "3001:3000"  # Use 3001 instead
```

## Common Commands

```bash
# View all logs
docker-compose logs -f

# Restart a service
docker-compose restart telegram-bot

# Stop all services
docker-compose down

# Stop and remove all data
docker-compose down -v

# Update to latest code
git pull
docker-compose up -d --build
```

## Need More Help?

- Review [Installation Guide](./02-installation.md) for manual setup
- Check [Development Guide](../04-development/01-local-setup.md) for dev environment
- See [Telegram Command Reference](../06-api-reference/02-telegram-commands.md)

---

[← Back to Getting Started](./README.md) | [Next: Installation →](./02-installation.md)
