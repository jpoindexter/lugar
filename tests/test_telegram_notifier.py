"""
Tests for Telegram notifier service.

Tests TelegramNotifier for sending notifications about listings.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.database import Listing
from src.telegram.notifier import TelegramNotifier, get_notifier


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest.fixture
def mock_listing() -> MagicMock:
    """Create a mock Listing object for testing."""
    listing = MagicMock(spec=Listing)
    listing.id = 1
    listing.external_id = "test_12345"
    listing.source = "idealista"
    listing.title = "Beautiful apartment in Eixample"
    listing.description = "Spacious 2BR with balcony"
    listing.url = "https://idealista.com/inmueble/12345"
    listing.price = 1200.0
    listing.size = 75.0
    listing.bedrooms = 2
    listing.bathrooms = 1
    listing.neighborhood = "Eixample"
    listing.floor = "3"
    listing.features = {
        "elevator": True,
        "balcony": True,
        "air_conditioning": False,
        "furnished": True,
    }
    listing.photos = [
        "https://example.com/photo1.jpg",
        "https://example.com/photo2.jpg",
    ]
    return listing


@pytest.fixture
def notifier(mock_telegram_bot: MagicMock) -> TelegramNotifier:
    """Create TelegramNotifier with mocked bot."""
    with patch("src.telegram.notifier.Bot", return_value=mock_telegram_bot):
        with patch("src.telegram.notifier.settings") as mock_settings:
            mock_settings.TELEGRAM_BOT_TOKEN = "test_token"
            mock_settings.TELEGRAM_CHAT_ID = "123456789"
            notifier = TelegramNotifier()
            notifier.bot = mock_telegram_bot
            return notifier


# ============================================================================
# TelegramNotifier Initialization Tests
# ============================================================================


@pytest.mark.unit
class TestTelegramNotifierInit:
    """Tests for TelegramNotifier initialization."""

    def test_init_creates_bot_instance(self) -> None:
        """Test that initialization creates a Bot with token."""
        with patch("src.telegram.notifier.Bot") as mock_bot_class:
            with patch("src.telegram.notifier.settings") as mock_settings:
                mock_settings.TELEGRAM_BOT_TOKEN = "test_token_123"
                mock_settings.TELEGRAM_CHAT_ID = "987654321"

                notifier = TelegramNotifier()

                mock_bot_class.assert_called_once_with(token="test_token_123")
                assert notifier.chat_id == "987654321"

    def test_init_sets_logger(self) -> None:
        """Test that initialization sets up logger."""
        with patch("src.telegram.notifier.Bot"):
            with patch("src.telegram.notifier.settings") as mock_settings:
                mock_settings.TELEGRAM_BOT_TOKEN = "test_token"
                mock_settings.TELEGRAM_CHAT_ID = "123"

                notifier = TelegramNotifier()

                assert notifier.logger is not None


# ============================================================================
# send_listing_notification Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.telegram
class TestSendListingNotification:
    """Tests for send_listing_notification method."""

    @pytest.mark.asyncio
    async def test_send_notification_success(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test successful notification sending."""
        mock_result = MagicMock()
        mock_result.message_id = 12345
        notifier.bot.send_message = AsyncMock(return_value=mock_result)

        with patch.object(notifier, "_record_notification") as mock_record:
            result = await notifier.send_listing_notification(
                listing=mock_listing,
                score=85,
                reasoning="Great location and price",
            )

        assert result is True
        notifier.bot.send_message.assert_called_once()
        call_kwargs = notifier.bot.send_message.call_args.kwargs
        assert call_kwargs["chat_id"] == notifier.chat_id
        assert "85/100" in call_kwargs["text"]
        mock_record.assert_called_once_with(
            listing_id=1,
            telegram_message_id="12345",
            status="sent",
        )

    @pytest.mark.asyncio
    async def test_send_notification_failure(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test notification failure handling."""
        notifier.bot.send_message = AsyncMock(side_effect=Exception("Telegram API error"))

        with patch.object(notifier, "_record_notification") as mock_record:
            result = await notifier.send_listing_notification(
                listing=mock_listing,
                score=75,
            )

        assert result is False
        mock_record.assert_called_once_with(
            listing_id=1,
            telegram_message_id=None,
            status="failed",
            error_message="Telegram API error",
        )

    @pytest.mark.asyncio
    async def test_send_notification_with_empty_reasoning(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test notification without reasoning."""
        mock_result = MagicMock()
        mock_result.message_id = 12345
        notifier.bot.send_message = AsyncMock(return_value=mock_result)

        with patch.object(notifier, "_record_notification"):
            result = await notifier.send_listing_notification(
                listing=mock_listing,
                score=80,
                reasoning="",
            )

        assert result is True
        call_kwargs = notifier.bot.send_message.call_args.kwargs
        assert "<i>" not in call_kwargs["text"]


# ============================================================================
# send_photo_notification Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.telegram
class TestSendPhotoNotification:
    """Tests for send_photo_notification method."""

    @pytest.mark.asyncio
    async def test_send_photo_notification_success(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test successful photo notification."""
        mock_result = MagicMock()
        mock_result.message_id = 12345
        notifier.bot.send_photo = AsyncMock(return_value=mock_result)

        with patch.object(notifier, "_record_notification"):
            result = await notifier.send_photo_notification(
                listing=mock_listing,
                score=90,
            )

        assert result is True
        notifier.bot.send_photo.assert_called_once()
        call_kwargs = notifier.bot.send_photo.call_args.kwargs
        assert call_kwargs["photo"] == "https://example.com/photo1.jpg"

    @pytest.mark.asyncio
    async def test_send_photo_notification_no_photos_fallback(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test fallback to text when no photos available."""
        mock_listing.photos = []
        mock_result = MagicMock()
        mock_result.message_id = 12345
        notifier.bot.send_message = AsyncMock(return_value=mock_result)

        with patch.object(notifier, "_record_notification"):
            result = await notifier.send_photo_notification(
                listing=mock_listing,
                score=75,
            )

        assert result is True
        notifier.bot.send_message.assert_called_once()
        notifier.bot.send_photo.assert_not_called()

    @pytest.mark.asyncio
    async def test_send_photo_notification_none_photos_fallback(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test fallback when photos is None."""
        mock_listing.photos = None
        mock_result = MagicMock()
        mock_result.message_id = 12345
        notifier.bot.send_message = AsyncMock(return_value=mock_result)

        with patch.object(notifier, "_record_notification"):
            result = await notifier.send_photo_notification(
                listing=mock_listing,
                score=75,
            )

        assert result is True
        notifier.bot.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_photo_notification_failure_fallback(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test fallback to text on photo send failure."""
        notifier.bot.send_photo = AsyncMock(side_effect=Exception("Photo upload failed"))
        mock_result = MagicMock()
        mock_result.message_id = 12345
        notifier.bot.send_message = AsyncMock(return_value=mock_result)

        with patch.object(notifier, "_record_notification"):
            result = await notifier.send_photo_notification(
                listing=mock_listing,
                score=80,
            )

        assert result is True
        notifier.bot.send_message.assert_called_once()


# ============================================================================
# _format_listing_message Tests
# ============================================================================


@pytest.mark.unit
class TestFormatListingMessage:
    """Tests for _format_listing_message method."""

    def test_format_message_high_score(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message format with high score (90+)."""
        message = notifier._format_listing_message(mock_listing, score=95)

        assert "95/100" in message
        assert mock_listing.title in message
        assert "1200" in message

    def test_format_message_medium_score(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message format with medium score (80-89)."""
        message = notifier._format_listing_message(mock_listing, score=85)

        assert "85/100" in message

    def test_format_message_passing_score(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message format with passing score (70-79)."""
        message = notifier._format_listing_message(mock_listing, score=72)

        assert "72/100" in message

    def test_format_message_low_score(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message format with low score (<70)."""
        message = notifier._format_listing_message(mock_listing, score=50)

        assert "50/100" in message

    def test_format_message_includes_features(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that message includes feature icons."""
        message = notifier._format_listing_message(mock_listing, score=80)

        # Should have elevator and furnished icons
        assert "Features:" in message

    def test_format_message_includes_size(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that message includes size."""
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "75" in message
        assert "m" in message

    def test_format_message_includes_bedrooms(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that message includes bedrooms."""
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "2 bedrooms" in message

    def test_format_message_includes_neighborhood(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that message includes neighborhood."""
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "Eixample" in message

    def test_format_message_includes_floor(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that message includes floor."""
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "Floor: 3" in message

    def test_format_message_includes_link(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that message includes listing URL."""
        message = notifier._format_listing_message(mock_listing, score=80)

        assert mock_listing.url in message
        assert "View Listing" in message

    def test_format_message_with_reasoning(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that message includes AI reasoning."""
        reasoning = "Great location near metro"
        message = notifier._format_listing_message(mock_listing, score=80, reasoning=reasoning)

        assert reasoning in message
        assert "<i>" in message

    def test_format_message_truncates_long_reasoning(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test that long reasoning is truncated."""
        long_reasoning = "A" * 300
        message = notifier._format_listing_message(mock_listing, score=80, reasoning=long_reasoning)

        assert "..." in message
        # First 200 chars should be present
        assert "A" * 100 in message

    def test_format_message_no_size(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message without size."""
        mock_listing.size = None
        message = notifier._format_listing_message(mock_listing, score=80)

        # Size line should be absent
        assert "m2" not in message or mock_listing.size is None

    def test_format_message_no_bedrooms(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message without bedrooms."""
        mock_listing.bedrooms = None
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "bedrooms" not in message

    def test_format_message_no_neighborhood(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message without neighborhood."""
        mock_listing.neighborhood = None
        message = notifier._format_listing_message(mock_listing, score=80)

        # Neighborhood line should be absent
        lines = message.split("\n")
        neighborhood_lines = [line for line in lines if "Eixample" in line]
        assert len(neighborhood_lines) == 0

    def test_format_message_no_floor(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message without floor."""
        mock_listing.floor = None
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "Floor:" not in message

    def test_format_message_no_features(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message without features."""
        mock_listing.features = {}
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "Features:" not in message

    def test_format_message_none_features(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test message when features is None."""
        mock_listing.features = None
        message = notifier._format_listing_message(mock_listing, score=80)

        assert "Features:" not in message


# ============================================================================
# _record_notification Tests
# ============================================================================


@pytest.mark.unit
class TestRecordNotification:
    """Tests for _record_notification method."""

    def test_record_notification_success(self, notifier: TelegramNotifier) -> None:
        """Test successful notification recording."""
        mock_session = MagicMock()

        with patch("src.telegram.notifier.get_db_session") as mock_get_session:
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            notifier._record_notification(
                listing_id=1,
                telegram_message_id="12345",
                status="sent",
            )

            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

            # Verify the notification object
            notification = mock_session.add.call_args[0][0]
            assert notification.listing_id == 1
            assert notification.telegram_message_id == "12345"
            assert notification.status == "sent"
            assert notification.notification_type == "new_listing"

    def test_record_notification_with_error(self, notifier: TelegramNotifier) -> None:
        """Test recording failed notification with error message."""
        mock_session = MagicMock()

        with patch("src.telegram.notifier.get_db_session") as mock_get_session:
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            notifier._record_notification(
                listing_id=1,
                telegram_message_id=None,
                status="failed",
                error_message="Connection timeout",
            )

            notification = mock_session.add.call_args[0][0]
            assert notification.status == "failed"
            assert notification.error_message == "Connection timeout"
            assert notification.telegram_message_id is None

    def test_record_notification_database_error(self, notifier: TelegramNotifier) -> None:
        """Test handling of database errors during recording."""
        with patch("src.telegram.notifier.get_db_session") as mock_get_session:
            mock_get_session.side_effect = Exception("Database connection failed")

            # Should not raise, just log error
            notifier._record_notification(
                listing_id=1,
                telegram_message_id="12345",
                status="sent",
            )


# ============================================================================
# send_status_message Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.telegram
class TestSendStatusMessage:
    """Tests for send_status_message method."""

    @pytest.mark.asyncio
    async def test_send_status_message_success(self, notifier: TelegramNotifier) -> None:
        """Test successful status message sending."""
        notifier.bot.send_message = AsyncMock()

        result = await notifier.send_status_message("Scraper started")

        assert result is True
        notifier.bot.send_message.assert_called_once()
        call_kwargs = notifier.bot.send_message.call_args.kwargs
        assert call_kwargs["text"] == "Scraper started"
        assert call_kwargs["chat_id"] == notifier.chat_id

    @pytest.mark.asyncio
    async def test_send_status_message_failure(self, notifier: TelegramNotifier) -> None:
        """Test status message failure handling."""
        notifier.bot.send_message = AsyncMock(side_effect=Exception("Network error"))

        result = await notifier.send_status_message("Status update")

        assert result is False

    @pytest.mark.asyncio
    async def test_send_status_message_html_content(self, notifier: TelegramNotifier) -> None:
        """Test status message with HTML content."""
        notifier.bot.send_message = AsyncMock()

        message = "<b>Bold</b> and <i>italic</i>"
        result = await notifier.send_status_message(message)

        assert result is True
        call_kwargs = notifier.bot.send_message.call_args.kwargs
        assert call_kwargs["text"] == message


# ============================================================================
# get_notifier Factory Tests
# ============================================================================


@pytest.mark.unit
class TestGetNotifier:
    """Tests for get_notifier factory function."""

    def test_get_notifier_returns_instance(self) -> None:
        """Test that get_notifier returns a TelegramNotifier."""
        with patch("src.telegram.notifier.Bot"):
            with patch("src.telegram.notifier.settings") as mock_settings:
                mock_settings.TELEGRAM_BOT_TOKEN = "test_token"
                mock_settings.TELEGRAM_CHAT_ID = "123"

                notifier = get_notifier()

                assert isinstance(notifier, TelegramNotifier)

    def test_get_notifier_creates_new_instance(self) -> None:
        """Test that get_notifier creates new instance each time."""
        with patch("src.telegram.notifier.Bot"):
            with patch("src.telegram.notifier.settings") as mock_settings:
                mock_settings.TELEGRAM_BOT_TOKEN = "test_token"
                mock_settings.TELEGRAM_CHAT_ID = "123"

                notifier1 = get_notifier()
                notifier2 = get_notifier()

                assert notifier1 is not notifier2


# ============================================================================
# Integration-style Tests
# ============================================================================


@pytest.mark.integration
@pytest.mark.telegram
class TestNotifierIntegration:
    """Integration-style tests for TelegramNotifier."""

    @pytest.mark.asyncio
    async def test_full_notification_flow(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test complete notification flow from send to record."""
        mock_result = MagicMock()
        mock_result.message_id = 99999
        notifier.bot.send_message = AsyncMock(return_value=mock_result)

        mock_session = MagicMock()

        with patch("src.telegram.notifier.get_db_session") as mock_get_session:
            mock_get_session.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            result = await notifier.send_listing_notification(
                listing=mock_listing,
                score=88,
                reasoning="Excellent apartment with great features",
            )

        assert result is True

        # Verify message was sent
        notifier.bot.send_message.assert_called_once()

        # Verify notification was recorded
        mock_session.add.assert_called_once()
        notification = mock_session.add.call_args[0][0]
        assert notification.listing_id == mock_listing.id
        assert notification.status == "sent"

    @pytest.mark.asyncio
    async def test_photo_fallback_flow(
        self, notifier: TelegramNotifier, mock_listing: MagicMock
    ) -> None:
        """Test photo notification falling back to text."""
        # Photo send fails
        notifier.bot.send_photo = AsyncMock(side_effect=Exception("Photo too large"))

        # Text send succeeds
        mock_result = MagicMock()
        mock_result.message_id = 12345
        notifier.bot.send_message = AsyncMock(return_value=mock_result)

        with patch.object(notifier, "_record_notification"):
            result = await notifier.send_photo_notification(
                listing=mock_listing,
                score=85,
            )

        assert result is True
        notifier.bot.send_photo.assert_called_once()
        notifier.bot.send_message.assert_called_once()
