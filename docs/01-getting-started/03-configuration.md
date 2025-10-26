# Configuration Guide

Complete reference for configuring Lugar.

## Environment Variables

Lugar uses environment variables for configuration. Copy `.env.example` to `.env` and customize.

### Required Variables

```bash
# Database
DATABASE_URL="postgresql://user:password@localhost:5432/lugar"

# Redis
REDIS_URL="redis://localhost:6379"

# Telegram Bot
TELEGRAM_BOT_TOKEN="123456789:ABCdef..."
TELEGRAM_CHAT_ID="-1001234567890"
```

### Optional Variables

```bash
# AI Configuration
ANTHROPIC_API_KEY="sk-ant-..."         # Claude API key
OPENAI_API_KEY="sk-..."                 # OpenAI API key (fallback)
AI_MODEL="claude-3-haiku-20240307"      # Model to use
AI_MAX_TOKENS=1024                      # Token limit per request
AI_TEMPERATURE=0.7                      # Creativity (0.0 - 1.0)

# Scraper Configuration
SCRAPE_INTERVAL_MINUTES=15              # How often to check for new listings
SCRAPE_TIMEOUT_SECONDS=30               # Max time per scrape
USER_AGENT="Mozilla/5.0..."             # Custom user agent (optional)

# MCP Configuration
MCP_SERVER_ENABLED=true                 # Enable MCP server
MCP_PORT=3001                           # MCP server port

# Notification Settings
NOTIFY_ON_STARTUP=true                  # Send startup message
NOTIFY_ON_ERROR=true                    # Send error alerts
QUIET_HOURS_START=23                    # No notifications after (hour)
QUIET_HOURS_END=8                       # No notifications before (hour)

# Application
NODE_ENV=development                    # development | production
LOG_LEVEL=info                          # debug | info | warn | error
PORT=8000                               # API server port
WEB_PORT=3000                           # Web dashboard port

# Security
JWT_SECRET="your-secret-key"            # For authentication
CORS_ORIGINS="http://localhost:3000"    # Allowed origins

# Monitoring (Optional)
SENTRY_DSN="https://..."                # Error tracking
```

## Search Preferences

Configure your apartment search criteria.

### Basic Criteria

Create `config/search-preferences.json`:

```json
{
  "price": {
    "min": 800,
    "max": 1400,
    "currency": "EUR"
  },
  "size": {
    "min": 50,
    "max": 80,
    "unit": "m²"
  },
  "bedrooms": {
    "min": 1,
    "max": 2
  },
  "bathrooms": {
    "min": 1
  },
  "neighborhoods": [
    "Eixample",
    "Gràcia",
    "Sant Antoni",
    "Poble Sec",
    "Born"
  ],
  "excludeNeighborhoods": [
    "Raval",
    "Barceloneta"
  ]
}
```

### Advanced Filters

```json
{
  "mustHave": [
    "elevator",
    "balcony",
    "air_conditioning"
  ],
  "niceToHave": [
    "parking",
    "storage_room",
    "terrace"
  ],
  "dealBreakers": [
    "ground_floor",
    "studio",
    "shared_apartment"
  ],
  "floor": {
    "min": 1,
    "max": 5,
    "preferHigher": true
  },
  "buildingAge": {
    "max": 30,
    "preferNewer": true
  }
}
```

### AI Preferences

Natural language preferences for AI filtering:

```json
{
  "aiPreferences": {
    "location": "Quiet street away from bars, close to metro, within 20min walk to city center",
    "building": "Well-maintained building, good natural light, not too old",
    "neighborhood": "Safe area, local amenities nearby, not too touristy",
    "dealBreakers": "No ground floor apartments, avoid noisy streets, must have good ventilation"
  }
}
```

## Scraper Configuration

Configure which listing sources to monitor.

Create `config/scrapers.json`:

```json
{
  "sources": [
    {
      "name": "idealista",
      "enabled": true,
      "priority": 1,
      "config": {
        "baseUrl": "https://www.idealista.com",
        "searchPath": "/alquiler-viviendas/barcelona-barcelona/",
        "filters": {
          "propertyType": "flat",
          "operation": "rent"
        }
      }
    },
    {
      "name": "fotocasa",
      "enabled": true,
      "priority": 2,
      "config": {
        "baseUrl": "https://www.fotocasa.es",
        "searchPath": "/es/alquiler/viviendas/barcelona-capital/todas-las-zonas/",
        "filters": {}
      }
    },
    {
      "name": "habitaclia",
      "enabled": false,
      "priority": 3,
      "config": {
        "baseUrl": "https://www.habitaclia.com",
        "searchPath": "/alquiler-barcelona.htm"
      }
    }
  ],
  "global": {
    "rateLimitPerMinute": 20,
    "retryAttempts": 3,
    "retryDelaySeconds": 5,
    "cacheResultsHours": 24
  }
}
```

## Telegram Bot Configuration

### Bot Commands

Customize available commands in `config/telegram.json`:

```json
{
  "commands": {
    "enabled": [
      "start",
      "help",
      "search",
      "pause",
      "resume",
      "status",
      "criteria",
      "stats"
    ],
    "adminOnly": [
      "logs",
      "restart",
      "config"
    ]
  },
  "admins": [
    "YOUR_TELEGRAM_USER_ID",
    "WIFE_TELEGRAM_USER_ID"
  ],
  "notifications": {
    "includePhoto": true,
    "includeMap": true,
    "includeDescription": true,
    "maxDescriptionLength": 300,
    "groupMultipleListings": false
  }
}
```

### Notification Templates

Customize message format in `config/notification-template.json`:

```json
{
  "newListing": {
    "template": "🏠 **New Apartment Found!**\n\n📍 {neighborhood}, {address}\n💰 €{price}/month\n📐 {size}m² | 🛏️ {bedrooms} bed | 🚿 {bathrooms} bath\n🏢 Floor {floor} {elevator}\n✨ {features}\n\n🔗 {url}\n👀 Posted {timeAgo}",
    "includePhoto": true,
    "buttons": [
      {"text": "❤️ Save", "callback": "save"},
      {"text": "👎 Hide", "callback": "hide"},
      {"text": "🔕 Similar", "callback": "mute_similar"}
    ]
  },
  "dailySummary": {
    "enabled": true,
    "time": "18:00",
    "template": "📊 **Daily Summary**\n\nNew listings: {count}\nAverage price: €{avgPrice}\nBest match: {bestMatch}\n\nView all: {webUrl}"
  }
}
```

## Database Configuration

### Connection Pooling

For production deployments, configure connection pooling:

```bash
DATABASE_URL="postgresql://user:pass@host:5432/lugar?pool_size=20&max_overflow=10"
```

### Migration Settings

Configure Alembic in `alembic.ini`:

```ini
[alembic]
script_location = migrations
prepend_sys_path = .
version_path_separator = os

[logging]
level = INFO
```

## Performance Tuning

### Redis Cache Settings

```bash
# Cache Configuration
REDIS_TTL_LISTINGS=3600          # 1 hour
REDIS_TTL_AI_RESPONSES=86400     # 24 hours
REDIS_TTL_SCRAPE_RESULTS=1800    # 30 minutes
REDIS_MAX_CONNECTIONS=50
```

### Job Queue

```bash
# Worker Configuration
WORKER_CONCURRENCY=4             # Parallel jobs
WORKER_MAX_RETRIES=3
WORKER_RETRY_DELAY=60            # Seconds
```

## Logging Configuration

Create `config/logging.json`:

```json
{
  "version": 1,
  "handlers": {
    "console": {
      "class": "logging.StreamHandler",
      "level": "INFO",
      "formatter": "detailed"
    },
    "file": {
      "class": "logging.handlers.RotatingFileHandler",
      "filename": "logs/lugar.log",
      "maxBytes": 10485760,
      "backupCount": 5,
      "level": "DEBUG",
      "formatter": "detailed"
    }
  },
  "formatters": {
    "detailed": {
      "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    }
  },
  "root": {
    "level": "INFO",
    "handlers": ["console", "file"]
  }
}
```

## Configuration by Environment

### Development

```bash
NODE_ENV=development
LOG_LEVEL=debug
SCRAPE_INTERVAL_MINUTES=60       # Less frequent in dev
AI_MODEL=mock                     # Use mock AI to save costs
```

### Production

```bash
NODE_ENV=production
LOG_LEVEL=info
SCRAPE_INTERVAL_MINUTES=15
AI_MODEL=claude-3-haiku-20240307
SENTRY_DSN=https://...           # Enable error tracking
```

### Testing

```bash
NODE_ENV=test
DATABASE_URL=postgresql://localhost:5432/lugar_test
REDIS_URL=redis://localhost:6379/1
LOG_LEVEL=warn
```

## Validation

Validate your configuration:

```bash
# Check environment variables
npm run config:validate

# Test database connection
npm run db:test

# Test Telegram bot
npm run telegram:test

# Test scrapers
npm run scraper:test
```

## Security Best Practices

### Protect Sensitive Data

```bash
# Never commit .env to git
echo ".env" >> .gitignore

# Use secrets management in production
# Railway: Use environment variables UI
# Render: Use environment groups
# Docker: Use secrets or env files
```

### Rotate Keys Regularly

```bash
# Generate new JWT secret
openssl rand -hex 32

# Rotate API keys every 90 days
```

### Restrict Access

```bash
# Limit CORS origins
CORS_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"

# Use firewall rules for database
# Only allow connections from app server IP
```

## Troubleshooting

### Configuration Not Loading

**Check .env file exists:**

```bash
ls -la .env
```

**Verify format:**

```bash
# Correct: KEY=value
# Wrong: KEY = value (no spaces)
# Wrong: KEY="value with spaces (missing closing quote)
```

### Invalid JSON Configuration

**Validate JSON:**

```bash
cat config/search-preferences.json | python -m json.tool
```

### Database Connection Issues

**Test connection:**

```bash
psql "postgresql://user:pass@host:5432/lugar"
```

**Common issues:**

- Wrong password/username
- Database doesn't exist
- PostgreSQL not running
- Firewall blocking connection

## Next Steps

- [Explore Architecture](../02-architecture/README.md) to understand how it all works
- [Customize AI Filters](../07-guides/03-customizing-ai-filters.md)
- [Deploy to Production](../05-deployment/README.md)

---

[← Back: Installation](./02-installation.md) | [Up: Getting Started](./README.md) | [Next: Architecture →](../02-architecture/README.md)
