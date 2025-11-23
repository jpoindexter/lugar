"""Tests for database module."""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import (
    Base,
    Listing,
    Notification,
    ScrapingRun,
    drop_db,
    get_db_session,
    get_engine,
    get_session_factory,
    health_check,
    init_db,
)


class TestDatabaseEngine:
    """Tests for database engine functions."""

    def test_get_engine_default(self):
        """Test getting engine with default URL."""
        with patch("src.database.settings") as mock_settings:
            mock_settings.DATABASE_URL = "sqlite:///:memory:"
            engine = get_engine()
            assert engine is not None

    def test_get_engine_custom_url(self):
        """Test getting engine with custom URL."""
        engine = get_engine("sqlite:///:memory:")
        assert engine is not None

    def test_get_session_factory(self):
        """Test getting session factory."""
        engine = create_engine("sqlite:///:memory:")
        factory = get_session_factory(engine)
        assert factory is not None


class TestDatabaseOperations:
    """Tests for database initialization and operations."""

    def test_init_db_creates_tables(self):
        """Test init_db creates all tables."""
        engine = create_engine("sqlite:///:memory:")
        init_db(engine)

        # Verify tables exist
        assert "listings" in Base.metadata.tables
        assert "scraping_runs" in Base.metadata.tables
        assert "notifications" in Base.metadata.tables

    def test_drop_db_removes_tables(self):
        """Test drop_db removes all tables."""
        engine = create_engine("sqlite:///:memory:")
        init_db(engine)
        drop_db(engine)

        # Tables should be empty after recreation
        init_db(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        assert session.query(Listing).count() == 0
        session.close()


class TestHealthCheck:
    """Tests for health check function."""

    def test_health_check_success(self):
        """Test health check returns True when database is available."""
        with patch("src.database.get_db_session") as mock_session:
            mock_ctx = MagicMock()
            mock_session.return_value.__enter__ = MagicMock(return_value=mock_ctx)
            mock_session.return_value.__exit__ = MagicMock(return_value=False)
            mock_ctx.execute.return_value = MagicMock()

            result = health_check()
            assert result is True

    def test_health_check_failure(self):
        """Test health check returns False when database fails."""
        with patch("src.database.get_db_session") as mock_session:
            mock_session.return_value.__enter__ = MagicMock(
                side_effect=Exception("Connection failed")
            )
            mock_session.return_value.__exit__ = MagicMock(return_value=False)

            result = health_check()
            assert result is False


class TestListingModel:
    """Tests for Listing model."""

    @pytest.fixture
    def session(self):
        """Create in-memory database session."""
        engine = create_engine("sqlite:///:memory:")
        init_db(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    def test_create_listing(self, session):
        """Test creating a listing."""
        listing = Listing(
            external_id="test_123",
            source="idealista",
            title="Test Apartment",
            price=1200,
            size=65,
            bedrooms=2,
            bathrooms=1,
            url="https://example.com/listing/123",
        )
        session.add(listing)
        session.commit()

        retrieved = session.query(Listing).filter_by(external_id="test_123").first()
        assert retrieved is not None
        assert retrieved.title == "Test Apartment"
        assert retrieved.price == 1200

    def test_listing_to_dict(self, session):
        """Test Listing.to_dict() serialization."""
        listing = Listing(
            external_id="test_456",
            source="fotocasa",
            title="Nice Flat",
            price=1500,
            size=80,
        )
        session.add(listing)
        session.commit()

        result = listing.to_dict()
        assert isinstance(result, dict)
        assert result["external_id"] == "test_456"
        assert result["source"] == "fotocasa"
        assert result["price"] == 1500

    def test_listing_with_features(self, session):
        """Test listing with JSON features."""
        listing = Listing(
            external_id="test_789",
            source="habitaclia",
            title="Furnished Apartment",
            price=1300,
            features={"elevator": True, "balcony": True, "furnished": True},
        )
        session.add(listing)
        session.commit()

        retrieved = session.query(Listing).filter_by(external_id="test_789").first()
        assert retrieved.features["elevator"] is True
        assert retrieved.features["balcony"] is True


class TestScrapingRunModel:
    """Tests for ScrapingRun model."""

    @pytest.fixture
    def session(self):
        """Create in-memory database session."""
        engine = create_engine("sqlite:///:memory:")
        init_db(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    def test_create_scraping_run(self, session):
        """Test creating a scraping run record."""
        run = ScrapingRun(
            source="idealista",
            status="success",
            listings_found=25,
            new_listings=10,
            duration_seconds=45.5,
        )
        session.add(run)
        session.commit()

        retrieved = session.query(ScrapingRun).first()
        assert retrieved.source == "idealista"
        assert retrieved.status == "success"
        assert retrieved.listings_found == 25


class TestNotificationModel:
    """Tests for Notification model."""

    @pytest.fixture
    def session(self):
        """Create in-memory database session."""
        engine = create_engine("sqlite:///:memory:")
        init_db(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    def test_create_notification(self, session):
        """Test creating a notification record."""
        # First create a listing
        listing = Listing(
            external_id="notif_test",
            source="idealista",
            title="Test",
            price=1000,
        )
        session.add(listing)
        session.commit()

        notification = Notification(
            listing_id=listing.id,
            notification_type="new_listing",
            telegram_message_id="12345",
            telegram_chat_id="-1001234567890",
            status="sent",
        )
        session.add(notification)
        session.commit()

        retrieved = session.query(Notification).first()
        assert retrieved.status == "sent"
        assert retrieved.telegram_message_id == "12345"


class TestGetDbSession:
    """Tests for get_db_session context manager."""

    def test_session_context_manager(self):
        """Test session context manager works correctly."""
        with patch("src.database._session_factory") as mock_factory:
            mock_session = MagicMock()
            mock_factory.return_value = mock_session

            with get_db_session() as session:
                assert session == mock_session

    def test_session_rollback_on_error(self):
        """Test session rolls back on error."""
        with patch("src.database._session_factory") as mock_factory:
            mock_session = MagicMock()
            mock_factory.return_value = mock_session

            try:
                with get_db_session():
                    raise Exception("Test error")
            except Exception:
                pass

            mock_session.rollback.assert_called_once()
