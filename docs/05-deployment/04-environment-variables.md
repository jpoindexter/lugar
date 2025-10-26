# Environment Variables Reference

**Last Updated**: 2025-10-26

---

## Database

```bash
DATABASE_URL=postgresql://user:pass@localhost:5432/lugar
```

---

## Telegram

```bash
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...  # From @BotFather
TELEGRAM_CHAT_ID=7592169050
```

---

## AI Configuration

```bash
# LM Studio (Local, FREE)
AI_PROVIDER=lm_studio
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_MODEL=Qwen2.5-14B-Instruct-Q6_K

# Fallback
AI_FALLBACK_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Parameters
AI_TEMPERATURE=0.0
AI_MAX_TOKENS=1000
```

---

## Scraping

```bash
SCRAPE_INTERVAL_MINUTES=30
SCRAPE_TIMEOUT_SECONDS=120
SCRAPE_MAX_RETRIES=3
SCRAPE_DELAY_SECONDS=2.0
```

---

## Redis

```bash
REDIS_URL=redis://localhost:6379/0
CACHE_TTL_SECONDS=3600
USE_CACHE=true
```

---

## Logging

```bash
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL
ENVIRONMENT=development  # development, staging, production
DEBUG=false
```

---

## Notifications

```bash
NOTIFICATION_THRESHOLD=70  # Minimum score to notify
NOTIFICATION_COOLDOWN_HOURS=24
```

---

## API Server

```bash
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=1
```
