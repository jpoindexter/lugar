"""Tests for configuration module."""

import json
import tempfile
from pathlib import Path

import pytest

from src.config import PreferencesConfig, ScrapersConfig, Settings


class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self, monkeypatch):
        """Test that default values are set correctly."""
        # Set required fields
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")

        settings = Settings()

        assert settings.AI_PROVIDER == "lm_studio"
        assert settings.AI_TEMPERATURE == 0.0
        assert settings.GEO_PROVIDER == "radar"
        assert settings.SCRAPE_DELAY_SECONDS == 2
        assert settings.NOTIFICATION_THRESHOLD == 70

    def test_required_fields_validation(self, monkeypatch):
        """Test that required fields raise errors when missing."""
        # Clear any existing env vars
        monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
        monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)

        with pytest.raises(Exception):  # Pydantic ValidationError
            Settings()

    def test_temperature_validation(self, monkeypatch):
        """Test AI temperature validation bounds."""
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")
        monkeypatch.setenv("AI_TEMPERATURE", "3.0")  # Invalid: > 2.0

        with pytest.raises(Exception):
            Settings()

    def test_environment_validation(self, monkeypatch):
        """Test environment variable validation."""
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")
        monkeypatch.setenv("ENVIRONMENT", "invalid-env")

        with pytest.raises(ValueError, match="ENVIRONMENT must be one of"):
            Settings()

    def test_valid_environments(self, monkeypatch):
        """Test valid environment values."""
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
        monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")

        for env in ["development", "staging", "production"]:
            monkeypatch.setenv("ENVIRONMENT", env)
            settings = Settings()
            assert settings.ENVIRONMENT == env


class TestPreferencesConfig:
    """Tests for PreferencesConfig class."""

    def test_load_valid_config(self):
        """Test loading valid preferences config."""
        config_data = {
            "criteria": {
                "price": {"min": 800, "max": 1400},
                "size": {"min": 50},
                "bedrooms": {"min": 1, "max": 2},
                "neighborhoods": ["Eixample", "Gràcia"],
                "features": {
                    "required": ["elevator"],
                    "preferred": ["balcony"],
                },
            },
            "notification_threshold": 75,
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            config_path = Path(f.name)

        try:
            config = PreferencesConfig(config_path)

            assert config.price_min == 800
            assert config.price_max == 1400
            assert config.size_min == 50
            assert config.bedrooms_min == 1
            assert config.bedrooms_max == 2
            assert config.neighborhoods == ["Eixample", "Gràcia"]
            assert config.required_features == ["elevator"]
            assert config.preferred_features == ["balcony"]
            assert config.notification_threshold == 75
        finally:
            config_path.unlink()

    def test_default_values(self):
        """Test default values when fields are missing."""
        config_data = {"criteria": {}}

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            config_path = Path(f.name)

        try:
            config = PreferencesConfig(config_path)

            assert config.price_min == 0
            assert config.price_max == 999999
            assert config.size_min == 0
            assert config.bedrooms_min == 0
            assert config.neighborhoods == []
            assert config.required_features == []
            assert config.notification_threshold == 70
        finally:
            config_path.unlink()

    def test_file_not_found(self):
        """Test error handling for missing config file."""
        with pytest.raises(FileNotFoundError, match="Preferences config not found"):
            PreferencesConfig(Path("/nonexistent/preferences.json"))

    def test_invalid_json(self):
        """Test error handling for malformed JSON."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{ invalid json }")
            config_path = Path(f.name)

        try:
            with pytest.raises(ValueError, match="Invalid JSON"):
                PreferencesConfig(config_path)
        finally:
            config_path.unlink()

    def test_to_dict(self):
        """Test serialization to dictionary."""
        config_data = {
            "criteria": {"price": {"min": 1000}},
            "notification_threshold": 80,
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            config_path = Path(f.name)

        try:
            config = PreferencesConfig(config_path)
            result = config.to_dict()

            assert "criteria" in result
            assert "notification_threshold" in result
            assert result["notification_threshold"] == 80
        finally:
            config_path.unlink()


class TestScrapersConfig:
    """Tests for ScrapersConfig class."""

    def test_load_valid_config(self):
        """Test loading valid scrapers config."""
        config_data = {
            "sources": [
                {"name": "idealista", "enabled": True, "priority": 1},
                {"name": "fotocasa", "enabled": False, "priority": 2},
                {"name": "habitaclia", "enabled": True, "priority": 3},
            ]
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            config_path = Path(f.name)

        try:
            config = ScrapersConfig(config_path)

            assert len(config.sources) == 3
            assert config.get_enabled_scrapers() == ["idealista", "habitaclia"]
            assert config.is_enabled("idealista") is True
            assert config.is_enabled("fotocasa") is False
            assert config.get_scraper_priority("idealista") == 1
            assert config.get_scraper_priority("habitaclia") == 3
        finally:
            config_path.unlink()

    def test_empty_sources(self):
        """Test config with no sources."""
        config_data = {"sources": []}

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            config_path = Path(f.name)

        try:
            config = ScrapersConfig(config_path)

            assert config.get_enabled_scrapers() == []
            assert config.is_enabled("idealista") is False
            assert config.get_scraper_priority("idealista") == 0
        finally:
            config_path.unlink()

    def test_file_not_found(self):
        """Test error handling for missing config file."""
        with pytest.raises(FileNotFoundError, match="Scrapers config not found"):
            ScrapersConfig(Path("/nonexistent/scrapers.json"))

    def test_invalid_json(self):
        """Test error handling for malformed JSON."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("not json")
            config_path = Path(f.name)

        try:
            with pytest.raises(ValueError, match="Invalid JSON"):
                ScrapersConfig(config_path)
        finally:
            config_path.unlink()

    def test_unknown_scraper(self):
        """Test behavior with unknown scraper name."""
        config_data = {"sources": [{"name": "idealista", "enabled": True}]}

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            config_path = Path(f.name)

        try:
            config = ScrapersConfig(config_path)

            assert config.is_enabled("unknown") is False
            assert config.get_scraper_priority("unknown") == 0
        finally:
            config_path.unlink()
