# Configuration Reference

**Last Updated**: 2025-10-26

---

## Settings Class

**File**: `src/config.py`

### Database

```python
DATABASE_URL: str  # PostgreSQL connection string
```

### Telegram

```python
TELEGRAM_BOT_TOKEN: str  # Required
TELEGRAM_CHAT_ID: str    # Required
```

### AI

```python
AI_PROVIDER: str               # "lm_studio", "anthropic", "openai"
AI_FALLBACK_PROVIDER: str      # Fallback provider
AI_TEMPERATURE: float          # 0.0-2.0
AI_MAX_TOKENS: int             # Max response tokens
LM_STUDIO_BASE_URL: str        # LM Studio endpoint
LM_STUDIO_MODEL: str           # Model name
ANTHROPIC_API_KEY: str | None  # Claude API key
```

### Scraping

```python
SCRAPE_INTERVAL_MINUTES: int     # 1-1440
SCRAPE_TIMEOUT_SECONDS: int      # 10-600
SCRAPE_MAX_RETRIES: int          # 0-10
SCRAPE_DELAY_SECONDS: float      # 0.5-60.0
```

### Caching

```python
REDIS_URL: str | None      # Redis connection
CACHE_TTL_SECONDS: int     # Cache lifetime
USE_CACHE: bool            # Enable caching
```

### Notifications

```python
NOTIFICATION_THRESHOLD: int          # 0-100
NOTIFICATION_COOLDOWN_HOURS: int     # 1-168
```

### Logging

```python
LOG_LEVEL: str         # DEBUG, INFO, WARNING, ERROR, CRITICAL
ENVIRONMENT: str       # development, staging, production
DEBUG: bool            # Debug mode
```

---

## PreferencesConfig

**File**: `config/preferences.json`

```python
preferences.price_min: int
preferences.price_max: int
preferences.size_min: int
preferences.bedrooms_min: int
preferences.neighborhoods: list[str]
preferences.required_features: list[str]
preferences.preferred_features: list[str]
```

---

## ScrapersConfig

**File**: `config/scrapers.json`

```python
scrapers_config.get_enabled_scrapers() -> list[str]
scrapers_config.is_enabled(scraper_name) -> bool
```

---

## Related Documentation

- [Configuration Guide](../01-getting-started/03-configuration.md)
- [Environment Variables](../05-deployment/04-environment-variables.md)
