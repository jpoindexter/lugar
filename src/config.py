"""
Configuration management for Lugar.

This module handles loading and validation of all configuration from:
- Environment variables (.env)
- JSON config files (preferences, scrapers)
- Default values

Configuration is loaded once at startup and accessed via the `settings` singleton.
"""

import json
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables and config files.

    All environment variables are prefixed with LUGAR_ to avoid conflicts.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ==================
    # Database
    # ==================
    DATABASE_URL: str = Field(
        default="postgresql://postgres:password@localhost:5432/lugar",
        description="PostgreSQL connection string",
    )

    # ==================
    # Telegram
    # ==================
    TELEGRAM_BOT_TOKEN: str = Field(
        ...,  # Required field
        description="Bot token from @BotFather",
    )
    TELEGRAM_CHAT_ID: str = Field(
        ...,  # Required field
        description="Group chat ID for notifications",
    )

    # ==================
    # AI Providers
    # ==================
    # LM Studio (local models)
    LM_STUDIO_BASE_URL: str = Field(
        default="http://localhost:1234/v1",
        description="LM Studio API base URL",
    )
    LM_STUDIO_API_KEY: str = Field(
        default="lm-studio",
        description="LM Studio API key (placeholder)",
    )
    LM_STUDIO_MODEL: str = Field(
        default="llama-3.1-8b-instruct",
        description="Local model name in LM Studio",
    )

    # Cloud providers (fallback)
    ANTHROPIC_API_KEY: str | None = Field(
        default=None,
        description="Anthropic Claude API key (fallback)",
    )
    OPENAI_API_KEY: str | None = Field(
        default=None,
        description="OpenAI API key (fallback)",
    )

    # AI Configuration
    AI_PROVIDER: str = Field(
        default="lm_studio",
        description="Primary AI provider: 'lm_studio', 'anthropic', or 'openai'",
    )
    AI_FALLBACK_PROVIDER: str | None = Field(
        default="anthropic",
        description="Fallback provider if primary fails",
    )
    AI_MODEL: str = Field(
        default="llama-3.1-8b-instruct",
        description="Model name for AI filtering",
    )
    AI_TEMPERATURE: float = Field(
        default=0.0,
        ge=0.0,
        le=2.0,
        description="AI temperature (0=deterministic, 2=creative)",
    )
    AI_MAX_TOKENS: int = Field(
        default=1000,
        ge=100,
        le=8000,
        description="Maximum tokens for AI responses",
    )

    # ==================
    # Geolocation Services
    # ==================
    GEO_PROVIDER: str = Field(
        default="radar",
        description="Primary geo provider: 'radar', 'osm', or 'auto'",
    )
    GEO_FALLBACK_ENABLED: bool = Field(
        default=True,
        description="Enable automatic failover to backup provider",
    )

    # Radar Maps API
    RADAR_SECRET_KEY: str | None = Field(
        default=None,
        description="Radar Maps API secret key (100K free/month)",
    )
    GEO_RADAR_QUOTA_LIMIT: int = Field(
        default=95000,
        ge=0,
        le=100000,
        description="Radar quota limit before switching to OSM",
    )

    # OpenStreetMap / Nominatim
    OSM_USER_AGENT: str = Field(
        default="Lugar-Apartment-Finder/1.0",
        description="User-Agent for OSM requests (required by usage policy)",
    )
    OSM_TIMEOUT_SECONDS: int = Field(
        default=5,
        ge=1,
        le=30,
        description="Timeout for OSM API requests",
    )
    OSRM_BASE_URL: str = Field(
        default="https://router.project-osrm.org",
        description="OSRM routing server base URL",
    )

    # ==================
    # Scraping
    # ==================
    SCRAPE_INTERVAL_MINUTES: int = Field(
        default=30,
        ge=1,
        le=1440,
        description="How often to run scrapers (1-1440 minutes)",
    )
    SCRAPE_TIMEOUT_SECONDS: int = Field(
        default=120,
        ge=10,
        le=600,
        description="HTTP request timeout",
    )
    SCRAPE_MAX_RETRIES: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Max retries for failed scraping attempts",
    )
    SCRAPE_DELAY_SECONDS: float = Field(
        default=2.0,
        ge=0.5,
        le=60.0,
        description="Polite delay between requests to same domain",
    )
    SCRAPE_PAGES_PER_SOURCE: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum pages to scrape per source",
    )
    SCRAPE_USER_AGENT: str = Field(
        default="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        description="User-Agent header for HTTP requests",
    )

    # ==================
    # Caching & Redis
    # ==================
    REDIS_URL: str | None = Field(
        default=None,
        description="Redis connection URL (if using Redis cache)",
    )
    CACHE_TTL_SECONDS: int = Field(
        default=3600,
        ge=60,
        le=86400,
        description="Cache time-to-live (1 hour default)",
    )
    USE_CACHE: bool = Field(
        default=True,
        description="Enable caching (disk cache if Redis not available)",
    )

    # ==================
    # Notifications
    # ==================
    NOTIFICATION_THRESHOLD: int = Field(
        default=70,
        ge=0,
        le=100,
        description="Minimum AI score to trigger notification",
    )
    NOTIFICATION_COOLDOWN_HOURS: int = Field(
        default=24,
        ge=1,
        le=168,
        description="Hours before re-notifying same listing (if updated)",
    )

    # ==================
    # Monitoring & Logging
    # ==================
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL",
    )
    SENTRY_DSN: str | None = Field(
        default=None,
        description="Sentry DSN for error tracking",
    )
    SENTRY_ENVIRONMENT: str = Field(
        default="production",
        description="Sentry environment name",
    )
    SENTRY_TRACES_SAMPLE_RATE: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        description="Percentage of transactions to trace (0.0-1.0)",
    )

    # ==================
    # API Server (Future)
    # ==================
    API_HOST: str = Field(
        default="0.0.0.0",
        description="FastAPI host",
    )
    API_PORT: int = Field(
        default=8000,
        ge=1000,
        le=65535,
        description="FastAPI port",
    )
    API_WORKERS: int = Field(
        default=1,
        ge=1,
        le=16,
        description="Uvicorn worker count",
    )

    # ==================
    # Environment
    # ==================
    ENVIRONMENT: str = Field(
        default="production",
        description="Environment: development, staging, production",
    )
    DEBUG: bool = Field(
        default=False,
        description="Enable debug mode",
    )

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is one of the allowed values."""
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v = v.upper()
        if v not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {allowed}")
        return v

    @field_validator("AI_PROVIDER")
    @classmethod
    def validate_ai_provider(cls, v: str) -> str:
        """Validate AI provider is supported."""
        allowed = {"lm_studio", "anthropic", "openai"}
        v = v.lower()
        if v not in allowed:
            raise ValueError(f"AI_PROVIDER must be one of {allowed}")
        return v

    @field_validator("GEO_PROVIDER")
    @classmethod
    def validate_geo_provider(cls, v: str) -> str:
        """Validate geo provider is supported."""
        allowed = {"radar", "osm", "auto"}
        v = v.lower()
        if v not in allowed:
            raise ValueError(f"GEO_PROVIDER must be one of {allowed}")
        return v

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment name."""
        allowed = {"development", "staging", "production"}
        v = v.lower()
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}")
        return v


class PreferencesConfig:
    """
    User preferences loaded from config/preferences.json.

    Defines search criteria and filtering rules.
    """

    def __init__(self, config_path: Path | None = None):
        """
        Load preferences from JSON file.

        Args:
            config_path: Path to preferences.json (defaults to config/preferences.json)
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "preferences.json"

        try:
            with open(config_path) as f:
                data = json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Preferences config not found: {config_path}. "
                "Copy config/preferences.example.json to config/preferences.json"
            ) from None
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Invalid JSON in preferences config {config_path}: {e}"
            ) from e

        self.criteria = data.get("criteria", {})
        self.notification_threshold = data.get("notification_threshold", 70)

    @property
    def price_min(self) -> int:
        """Minimum monthly rent."""
        return self.criteria.get("price", {}).get("min", 0)

    @property
    def price_max(self) -> int:
        """Maximum monthly rent."""
        return self.criteria.get("price", {}).get("max", 999999)

    @property
    def size_min(self) -> int:
        """Minimum size in square meters."""
        return self.criteria.get("size", {}).get("min", 0)

    @property
    def size_max(self) -> int | None:
        """Maximum size in square meters."""
        return self.criteria.get("size", {}).get("max")

    @property
    def bedrooms_min(self) -> int:
        """Minimum number of bedrooms."""
        return self.criteria.get("bedrooms", {}).get("min", 0)

    @property
    def bedrooms_max(self) -> int | None:
        """Maximum number of bedrooms."""
        return self.criteria.get("bedrooms", {}).get("max")

    @property
    def neighborhoods(self) -> list[str]:
        """List of preferred neighborhoods."""
        return self.criteria.get("neighborhoods", [])

    @property
    def required_features(self) -> list[str]:
        """Features that must be present."""
        return self.criteria.get("features", {}).get("required", [])

    @property
    def preferred_features(self) -> list[str]:
        """Features that are nice to have."""
        return self.criteria.get("features", {}).get("preferred", [])

    @property
    def natural_language_criteria(self) -> list[str]:
        """Natural language filtering rules for AI."""
        return self.criteria.get("natural_language", [])

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "criteria": self.criteria,
            "notification_threshold": self.notification_threshold,
        }


class ScrapersConfig:
    """
    Scrapers configuration loaded from config/scrapers.json.

    Defines which scrapers are enabled and their priority.
    """

    def __init__(self, config_path: Path | None = None):
        """
        Load scrapers config from JSON file.

        Args:
            config_path: Path to scrapers.json (defaults to config/scrapers.json)
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "scrapers.json"

        try:
            with open(config_path) as f:
                data = json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Scrapers config not found: {config_path}. "
                "Copy config/scrapers.example.json to config/scrapers.json"
            ) from None
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Invalid JSON in scrapers config {config_path}: {e}"
            ) from e

        self.sources = data.get("sources", [])

    def get_enabled_scrapers(self) -> list[str]:
        """Get list of enabled scraper names."""
        return [s["name"] for s in self.sources if s.get("enabled", False)]

    def get_scraper_priority(self, scraper_name: str) -> int:
        """Get priority for a specific scraper (higher = run first)."""
        for source in self.sources:
            if source["name"] == scraper_name:
                return source.get("priority", 0)
        return 0

    def is_enabled(self, scraper_name: str) -> bool:
        """Check if scraper is enabled."""
        return scraper_name in self.get_enabled_scrapers()


# Singleton instances
settings: Settings = Settings()
preferences: PreferencesConfig = PreferencesConfig()
scrapers_config: ScrapersConfig = ScrapersConfig()


def reload_config():
    """
    Reload all configuration from files.

    Useful for hot-reloading config changes without restarting the app.
    """
    global settings, preferences, scrapers_config

    settings = Settings()
    preferences = PreferencesConfig()
    scrapers_config = ScrapersConfig()


def get_config_summary() -> dict[str, Any]:
    """
    Get summary of current configuration for debugging.

    Returns:
        Dictionary with sanitized config (API keys redacted)
    """
    return {
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG,
        "log_level": settings.LOG_LEVEL,
        "database_url": settings.DATABASE_URL.split("@")[-1] if "@" in settings.DATABASE_URL else "***",
        "telegram_configured": bool(settings.TELEGRAM_BOT_TOKEN),
        "ai_provider": settings.AI_PROVIDER,
        "ai_model": settings.AI_MODEL,
        "scrape_interval": settings.SCRAPE_INTERVAL_MINUTES,
        "notification_threshold": settings.NOTIFICATION_THRESHOLD,
        "enabled_scrapers": scrapers_config.get_enabled_scrapers(),
        "price_range": f"€{preferences.price_min}-{preferences.price_max}",
        "size_min": f"{preferences.size_min}m²",
        "bedrooms_min": preferences.bedrooms_min,
        "neighborhoods": preferences.neighborhoods,
        "cache_enabled": settings.USE_CACHE,
        "sentry_enabled": bool(settings.SENTRY_DSN),
    }
