"""
Tests for Telegram bot functionality.

Tests cover all bot commands, error handling, and initialization.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from telegram import Chat, Message, Update, User
from telegram.ext import ContextTypes

from src.telegram.bot import LugarBot


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def bot():
    """Create LugarBot instance with mocked application."""
    with patch("src.telegram.bot.Application") as mock_app_class:
        mock_app = MagicMock()
        mock_app_class.builder.return_value.token.return_value.build.return_value = mock_app
        bot = LugarBot()
        yield bot


@pytest.fixture
def mock_update():
    """Create mock Telegram Update with message."""
    user = User(id=123456789, first_name="Test", is_bot=False)
    chat = Chat(id=123456789, type="private")
    message = MagicMock(spec=Message)
    message.chat = chat
    message.from_user = user
    message.reply_html = AsyncMock()

    update = MagicMock(spec=Update)
    update.message = message
    return update


@pytest.fixture
def mock_update_no_message():
    """Create mock Update without message."""
    update = MagicMock(spec=Update)
    update.message = None
    return update


@pytest.fixture
def mock_context():
    """Create mock callback context."""
    context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
    context.error = Exception("Test error")
    return context


@pytest.fixture
def mock_listing():
    """Create mock Listing object."""
    listing = MagicMock()
    listing.price = 1200
    listing.size = 65
    listing.neighborhood = "Eixample"
    listing.ai_score = 85
    listing.url = "https://example.com/listing/123"
    listing.created_at = datetime.now(timezone.utc)
    listing.is_active = True
    return listing


@pytest.fixture
def mock_scraping_run():
    """Create mock ScrapingRun object."""
    run = MagicMock()
    run.started_at = datetime.now(timezone.utc)
    run.status = "completed"
    run.new_listings = 5
    return run


# ============================================================================
# Initialization Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.telegram
class TestLugarBotInitialization:
    """Tests for LugarBot initialization and handler setup."""

    def test_bot_initialization(self):
        """Test that LugarBot initializes with correct handlers."""
        with patch("src.telegram.bot.Application") as mock_app_class:
            mock_app = MagicMock()
            mock_app_class.builder.return_value.token.return_value.build.return_value = mock_app

            bot = LugarBot()

            # Verify application was built
            mock_app_class.builder.assert_called_once()

            # Verify handlers were added (7 command handlers + 1 error handler)
            assert mock_app.add_handler.call_count == 7
            mock_app.add_error_handler.assert_called_once()

    def test_handler_setup_registers_all_commands(self):
        """Test that all expected command handlers are registered."""
        with patch("src.telegram.bot.Application") as mock_app_class:
            mock_app = MagicMock()
            mock_app_class.builder.return_value.token.return_value.build.return_value = mock_app

            bot = LugarBot()

            # Get all registered handler commands
            registered_commands = []
            for call in mock_app.add_handler.call_args_list:
                handler = call[0][0]
                if hasattr(handler, "commands"):
                    registered_commands.extend(handler.commands)

            expected_commands = ["start", "help", "status", "stats", "settings", "recent", "top"]
            for cmd in expected_commands:
                assert cmd in registered_commands, f"Command /{cmd} not registered"


# ============================================================================
# Command Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestCmdStart:
    """Tests for /start command."""

    async def test_cmd_start_sends_welcome_message(self, bot, mock_update, mock_context):
        """Test that /start sends welcome message with command list."""
        await bot.cmd_start(mock_update, mock_context)

        mock_update.message.reply_html.assert_called_once()
        message = mock_update.message.reply_html.call_args[0][0]

        assert "Welcome to Lugar" in message
        assert "/status" in message
        assert "/stats" in message
        assert "/recent" in message
        assert "/top" in message
        assert "/settings" in message
        assert "/help" in message

    async def test_cmd_start_handles_missing_message(
        self, bot, mock_update_no_message, mock_context
    ):
        """Test that /start returns early when message is None."""
        await bot.cmd_start(mock_update_no_message, mock_context)
        # Should not raise an error


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestCmdHelp:
    """Tests for /help command."""

    async def test_cmd_help_sends_commands_list(self, bot, mock_update, mock_context):
        """Test that /help sends complete commands list."""
        await bot.cmd_help(mock_update, mock_context)

        mock_update.message.reply_html.assert_called_once()
        message = mock_update.message.reply_html.call_args[0][0]

        assert "Lugar Commands" in message
        assert "/status" in message
        assert "/stats" in message
        assert "/settings" in message
        assert "/recent" in message
        assert "/top" in message

    async def test_cmd_help_handles_missing_message(
        self, bot, mock_update_no_message, mock_context
    ):
        """Test that /help returns early when message is None."""
        await bot.cmd_help(mock_update_no_message, mock_context)
        # Should not raise an error


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestCmdStatus:
    """Tests for /status command."""

    async def test_cmd_status_with_database_data(
        self, bot, mock_update, mock_context, mock_listing, mock_scraping_run
    ):
        """Test that /status displays database information correctly."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_session = MagicMock()
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            # Mock query results
            mock_session.query.return_value.order_by.return_value.first.return_value = (
                mock_scraping_run
            )
            mock_session.query.return_value.count.return_value = 100
            mock_session.query.return_value.filter.return_value.count.return_value = 80

            with patch("src.telegram.bot.scrapers_config") as mock_scrapers:
                mock_scrapers.get_enabled_scrapers.return_value = ["idealista", "fotocasa"]

                await bot.cmd_status(mock_update, mock_context)

                mock_update.message.reply_html.assert_called_once()
                message = mock_update.message.reply_html.call_args[0][0]

                assert "Lugar Status" in message
                assert "idealista" in message
                assert "fotocasa" in message
                assert "100" in message  # Total listings
                assert "80" in message  # Active listings
                assert "completed" in message  # Status

    async def test_cmd_status_handles_database_error(self, bot, mock_update, mock_context):
        """Test that /status handles database errors gracefully."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_get_session.return_value.__enter__ = MagicMock(
                side_effect=Exception("Database connection failed")
            )

            await bot.cmd_status(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]
            assert "Error fetching status" in message

    async def test_cmd_status_handles_missing_message(
        self, bot, mock_update_no_message, mock_context
    ):
        """Test that /status returns early when message is None."""
        await bot.cmd_status(mock_update_no_message, mock_context)
        # Should not raise an error


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestCmdStats:
    """Tests for /stats command."""

    async def test_cmd_stats_returns_statistics(self, bot, mock_update, mock_context):
        """Test that /stats returns correct statistics."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_session = MagicMock()
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            # Mock query chain for total
            mock_query = MagicMock()
            mock_session.query.return_value = mock_query
            mock_query.count.return_value = 150
            mock_query.filter.return_value.count.return_value = 120
            mock_query.filter.return_value.scalar.return_value = 72.5

            await bot.cmd_stats(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]

            assert "Statistics" in message
            assert "Total listings" in message
            assert "Scored listings" in message
            assert "Average score" in message
            assert "Notifications sent" in message

    async def test_cmd_stats_handles_database_error(self, bot, mock_update, mock_context):
        """Test that /stats handles database errors gracefully."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_get_session.return_value.__enter__ = MagicMock(
                side_effect=Exception("Database error")
            )

            await bot.cmd_stats(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]
            assert "Error fetching statistics" in message

    async def test_cmd_stats_handles_missing_message(
        self, bot, mock_update_no_message, mock_context
    ):
        """Test that /stats returns early when message is None."""
        await bot.cmd_stats(mock_update_no_message, mock_context)
        # Should not raise an error


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestCmdSettings:
    """Tests for /settings command."""

    async def test_cmd_settings_shows_preferences(self, bot, mock_update, mock_context):
        """Test that /settings displays user preferences."""
        with patch("src.telegram.bot.preferences") as mock_prefs:
            mock_prefs.price_min = 800
            mock_prefs.price_max = 1400
            mock_prefs.size_min = 50
            mock_prefs.bedrooms_min = 1
            mock_prefs.neighborhoods = ["Eixample", "Gracia"]
            mock_prefs.required_features = ["elevator"]
            mock_prefs.preferred_features = ["balcony", "A/C"]
            mock_prefs.notification_threshold = 70

            await bot.cmd_settings(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]

            assert "Search Preferences" in message
            assert "800" in message
            assert "1400" in message
            assert "50" in message
            assert "Eixample" in message
            assert "elevator" in message
            assert "balcony" in message
            assert "70" in message

    async def test_cmd_settings_handles_empty_preferences(self, bot, mock_update, mock_context):
        """Test that /settings handles empty/None preferences."""
        with patch("src.telegram.bot.preferences") as mock_prefs:
            mock_prefs.price_min = 0
            mock_prefs.price_max = 5000
            mock_prefs.size_min = 0
            mock_prefs.bedrooms_min = 0
            mock_prefs.neighborhoods = []
            mock_prefs.required_features = []
            mock_prefs.preferred_features = []
            mock_prefs.notification_threshold = 70

            await bot.cmd_settings(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]

            assert "Any" in message  # Empty neighborhoods
            assert "None" in message  # Empty features

    async def test_cmd_settings_handles_missing_message(
        self, bot, mock_update_no_message, mock_context
    ):
        """Test that /settings returns early when message is None."""
        await bot.cmd_settings(mock_update_no_message, mock_context)
        # Should not raise an error


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestCmdRecent:
    """Tests for /recent command."""

    async def test_cmd_recent_shows_listings(self, bot, mock_update, mock_context, mock_listing):
        """Test that /recent displays recent listings."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_session = MagicMock()
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            # Create multiple mock listings
            listings = [mock_listing for _ in range(3)]
            mock_session.query.return_value.order_by.return_value.limit.return_value.all.return_value = listings

            await bot.cmd_recent(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            call_args = mock_update.message.reply_html.call_args
            message = call_args[0][0]

            assert "Recent Listings" in message
            assert "1200" in message  # Price
            assert "65" in message  # Size
            assert "Eixample" in message  # Neighborhood
            assert "85/100" in message  # Score
            assert call_args[1]["disable_web_page_preview"] is True

    async def test_cmd_recent_with_no_listings(self, bot, mock_update, mock_context):
        """Test that /recent handles empty listing result."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_session = MagicMock()
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            mock_session.query.return_value.order_by.return_value.limit.return_value.all.return_value = []

            await bot.cmd_recent(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]
            assert "No listings found" in message

    async def test_cmd_recent_handles_database_error(self, bot, mock_update, mock_context):
        """Test that /recent handles database errors gracefully."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_get_session.return_value.__enter__ = MagicMock(
                side_effect=Exception("Database error")
            )

            await bot.cmd_recent(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]
            assert "Error fetching listings" in message

    async def test_cmd_recent_handles_missing_message(
        self, bot, mock_update_no_message, mock_context
    ):
        """Test that /recent returns early when message is None."""
        await bot.cmd_recent(mock_update_no_message, mock_context)
        # Should not raise an error


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestCmdTop:
    """Tests for /top command."""

    async def test_cmd_top_shows_top_scored(self, bot, mock_update, mock_context, mock_listing):
        """Test that /top displays top scored listings."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_session = MagicMock()
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            # Create listings with different scores
            listings = [mock_listing for _ in range(5)]
            mock_session.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = listings

            await bot.cmd_top(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            call_args = mock_update.message.reply_html.call_args
            message = call_args[0][0]

            assert "Top Scored Listings" in message
            assert "85/100" in message  # Score
            assert "1200" in message  # Price
            assert call_args[1]["disable_web_page_preview"] is True

    async def test_cmd_top_with_no_scored_listings(self, bot, mock_update, mock_context):
        """Test that /top handles empty scored listings result."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_session = MagicMock()
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            mock_session.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = []

            await bot.cmd_top(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]
            assert "No scored listings" in message

    async def test_cmd_top_handles_database_error(self, bot, mock_update, mock_context):
        """Test that /top handles database errors gracefully."""
        with patch("src.telegram.bot.get_db_session") as mock_get_session:
            mock_get_session.return_value.__enter__ = MagicMock(
                side_effect=Exception("Database error")
            )

            await bot.cmd_top(mock_update, mock_context)

            mock_update.message.reply_html.assert_called_once()
            message = mock_update.message.reply_html.call_args[0][0]
            assert "Error fetching listings" in message

    async def test_cmd_top_handles_missing_message(self, bot, mock_update_no_message, mock_context):
        """Test that /top returns early when message is None."""
        await bot.cmd_top(mock_update_no_message, mock_context)
        # Should not raise an error


# ============================================================================
# Error Handler Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.telegram
@pytest.mark.asyncio
class TestErrorHandler:
    """Tests for bot error handler."""

    async def test_error_handler_logs_errors(self, bot, mock_update, mock_context):
        """Test that error_handler logs errors correctly."""
        mock_context.error = ValueError("Test error message")

        with patch.object(bot.logger, "error") as mock_logger:
            await bot.error_handler(mock_update, mock_context)

            mock_logger.assert_called_once()
            call_kwargs = mock_logger.call_args[1]
            assert "Test error message" in call_kwargs["error"]
            assert "update" in call_kwargs

    async def test_error_handler_handles_none_update(self, bot, mock_context):
        """Test that error_handler handles None update."""
        mock_context.error = Exception("Error with no update")

        with patch.object(bot.logger, "error") as mock_logger:
            await bot.error_handler(None, mock_context)

            mock_logger.assert_called_once()
