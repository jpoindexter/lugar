"""
Tests for scheduler integration.

Tests the ScraperScheduler class, particularly the _score_and_notify_new_listings()
method which is the critical integration point between scraping, AI scoring,
and Telegram notifications.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base, Listing
from src.scheduler import ScraperScheduler


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def test_db_session():
    """Create in-memory SQLite database with tables for testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        engine.dispose()


@pytest.fixture
def sample_listing(test_db_session) -> Listing:
    """Create a sample unscored listing in the database."""
    listing = Listing(
        external_id="test_123",
        source="idealista",
        title="Beautiful apartment in Eixample",
        url="https://idealista.com/test/123",
        price=1200,
        size=60,
        bedrooms=2,
        bathrooms=1,
        neighborhood="Eixample",
        is_active=True,
        ai_score=None,
        created_at=datetime.now(timezone.utc),
    )
    test_db_session.add(listing)
    test_db_session.commit()
    return listing


@pytest.fixture
def multiple_listings(test_db_session) -> list[Listing]:
    """Create multiple unscored listings in the database."""
    listings = []
    for i in range(5):
        listing = Listing(
            external_id=f"test_{i}",
            source="idealista",
            title=f"Apartment {i}",
            url=f"https://idealista.com/test/{i}",
            price=1000 + (i * 100),
            size=50 + (i * 10),
            bedrooms=1 + (i % 3),
            bathrooms=1,
            neighborhood="Eixample",
            is_active=True,
            ai_score=None,
            created_at=datetime.now(timezone.utc),
        )
        test_db_session.add(listing)
        listings.append(listing)
    test_db_session.commit()
    return listings


@pytest.fixture
def scored_listing(test_db_session) -> Listing:
    """Create a listing that already has an AI score."""
    listing = Listing(
        external_id="scored_123",
        source="idealista",
        title="Already scored apartment",
        url="https://idealista.com/scored/123",
        price=1100,
        size=55,
        bedrooms=2,
        bathrooms=1,
        neighborhood="Gràcia",
        is_active=True,
        ai_score=75,
        ai_reasoning="Good location and price",
        ai_analyzed_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )
    test_db_session.add(listing)
    test_db_session.commit()
    return listing


@pytest.fixture
def mock_filter_agent():
    """Create mock FilterAgent that returns scoring results."""
    agent = MagicMock()
    agent.score_listing = MagicMock(
        return_value={
            "score": 85,
            "reasoning": "Great apartment with good features",
            "pros": ["Good location", "Reasonable price"],
            "cons": ["No balcony"],
            "red_flags": [],
        }
    )
    return agent


@pytest.fixture
def mock_notifier():
    """Create mock TelegramNotifier."""
    notifier = MagicMock()
    notifier.send_listing_notification = AsyncMock(return_value=True)
    return notifier


# ============================================================================
# Initialization Tests
# ============================================================================


@pytest.mark.unit
class TestScraperSchedulerInit:
    """Tests for ScraperScheduler initialization."""

    def test_initialization_creates_scheduler(self):
        """Test that ScraperScheduler initializes with correct attributes."""
        scheduler = ScraperScheduler()

        assert scheduler.scheduler is not None
        assert scheduler.is_running is False
        assert scheduler.logger is not None

    def test_initialization_scheduler_is_async(self):
        """Test that scheduler is AsyncIOScheduler."""
        from apscheduler.schedulers.asyncio import AsyncIOScheduler

        scheduler = ScraperScheduler()

        assert isinstance(scheduler.scheduler, AsyncIOScheduler)


# ============================================================================
# Score and Notify Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
class TestScoreAndNotifyNewListings:
    """Tests for _score_and_notify_new_listings method."""

    async def test_scores_unscored_listings(
        self, test_db_session, sample_listing, mock_filter_agent, mock_notifier
    ):
        """Test that unscored listings get scored by AI."""
        scheduler = ScraperScheduler()

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
        ):
            # Make get_db_session return our test session
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Verify filter agent was called
            mock_filter_agent.score_listing.assert_called_once_with(sample_listing)

    async def test_no_unscored_listings_exits_early(
        self, test_db_session, scored_listing, mock_filter_agent, mock_notifier
    ):
        """Test that method exits early when no unscored listings exist."""
        scheduler = ScraperScheduler()

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
        ):
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Verify filter agent was not called
            mock_filter_agent.score_listing.assert_not_called()
            mock_notifier.send_listing_notification.assert_not_called()

    async def test_updates_database_fields_correctly(
        self, test_db_session, sample_listing, mock_filter_agent, mock_notifier
    ):
        """Test that AI scoring results are saved to database correctly."""
        scheduler = ScraperScheduler()

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
        ):
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Refresh listing from database
            test_db_session.refresh(sample_listing)

            # Verify all AI fields were updated
            assert sample_listing.ai_score == 85
            assert sample_listing.ai_reasoning == "Great apartment with good features"
            assert sample_listing.ai_pros == ["Good location", "Reasonable price"]
            assert sample_listing.ai_cons == ["No balcony"]
            assert sample_listing.ai_red_flags == []
            assert sample_listing.ai_analyzed_at is not None

    async def test_sends_notification_for_high_scores(
        self, test_db_session, sample_listing, mock_filter_agent, mock_notifier
    ):
        """Test that notifications are sent for listings above threshold."""
        scheduler = ScraperScheduler()

        # Mock returns score of 85 (above default threshold of 70)
        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Verify notification was sent
            mock_notifier.send_listing_notification.assert_called_once()
            call_kwargs = mock_notifier.send_listing_notification.call_args.kwargs
            assert call_kwargs["listing"] == sample_listing
            assert call_kwargs["score"] == 85
            assert call_kwargs["reasoning"] == "Great apartment with good features"

    async def test_skips_notification_for_low_scores(
        self, test_db_session, sample_listing, mock_notifier
    ):
        """Test that notifications are skipped for listings below threshold."""
        scheduler = ScraperScheduler()

        # Create mock that returns low score
        low_score_agent = MagicMock()
        low_score_agent.score_listing = MagicMock(
            return_value={
                "score": 50,
                "reasoning": "Below average apartment",
                "pros": [],
                "cons": ["Too expensive", "Bad location"],
                "red_flags": ["Possible scam"],
            }
        )

        with (
            patch("src.scheduler.get_filter_agent", return_value=low_score_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Verify notification was NOT sent
            mock_notifier.send_listing_notification.assert_not_called()

            # But listing was still scored
            test_db_session.refresh(sample_listing)
            assert sample_listing.ai_score == 50

    async def test_handles_individual_listing_failures(
        self, test_db_session, multiple_listings, mock_notifier
    ):
        """Test that failures for one listing don't stop processing others."""
        scheduler = ScraperScheduler()

        # Create agent that fails on second listing
        call_count = 0

        def score_with_failure(listing):
            nonlocal call_count
            call_count += 1
            if call_count == 2:
                raise ValueError("Simulated AI failure")
            return {
                "score": 80,
                "reasoning": "Good apartment",
                "pros": ["Nice"],
                "cons": [],
                "red_flags": [],
            }

        failing_agent = MagicMock()
        failing_agent.score_listing = MagicMock(side_effect=score_with_failure)

        with (
            patch("src.scheduler.get_filter_agent", return_value=failing_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            # Should not raise exception
            await scheduler._score_and_notify_new_listings()

            # All 5 listings should have been attempted
            assert failing_agent.score_listing.call_count == 5

            # 4 should be scored (1 failed)
            scored_count = sum(1 for listing in multiple_listings if listing.ai_score is not None)
            assert scored_count == 4

    async def test_batch_commit_behavior(
        self, test_db_session, multiple_listings, mock_filter_agent, mock_notifier
    ):
        """Test that all updates are committed in a single batch."""
        scheduler = ScraperScheduler()
        commit_called = False

        def track_commit():
            nonlocal commit_called
            commit_called = True

        # Spy on session commit
        original_commit = test_db_session.commit
        test_db_session.commit = track_commit

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Verify commit was called (once for all updates)
            assert commit_called is True

        # Restore original commit
        test_db_session.commit = original_commit

    async def test_only_active_listings_are_scored(
        self, test_db_session, mock_filter_agent, mock_notifier
    ):
        """Test that inactive listings are not scored."""
        # Create active and inactive listings
        active_listing = Listing(
            external_id="active_1",
            source="idealista",
            title="Active apartment",
            url="https://idealista.com/active/1",
            price=1200,
            is_active=True,
            ai_score=None,
            created_at=datetime.now(timezone.utc),
        )
        inactive_listing = Listing(
            external_id="inactive_1",
            source="idealista",
            title="Inactive apartment",
            url="https://idealista.com/inactive/1",
            price=1100,
            is_active=False,
            ai_score=None,
            created_at=datetime.now(timezone.utc),
        )
        test_db_session.add_all([active_listing, inactive_listing])
        test_db_session.commit()

        scheduler = ScraperScheduler()

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Only active listing should be scored
            assert mock_filter_agent.score_listing.call_count == 1

            test_db_session.refresh(active_listing)
            test_db_session.refresh(inactive_listing)

            assert active_listing.ai_score == 85
            assert inactive_listing.ai_score is None

    async def test_notification_failure_continues_processing(
        self, test_db_session, sample_listing, mock_filter_agent
    ):
        """Test that notification failure doesn't stop the process."""
        scheduler = ScraperScheduler()

        # Create notifier that fails
        failing_notifier = MagicMock()
        failing_notifier.send_listing_notification = AsyncMock(return_value=False)

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=failing_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            # Should not raise
            await scheduler._score_and_notify_new_listings()

            # Listing should still be scored
            test_db_session.refresh(sample_listing)
            assert sample_listing.ai_score == 85

    async def test_respects_batch_limit(self, test_db_session, mock_filter_agent, mock_notifier):
        """Test that only 50 listings are processed per batch."""
        # Create 60 listings
        for i in range(60):
            listing = Listing(
                external_id=f"batch_test_{i}",
                source="idealista",
                title=f"Apartment {i}",
                url=f"https://idealista.com/batch/{i}",
                price=1000 + i,
                is_active=True,
                ai_score=None,
                created_at=datetime.now(timezone.utc),
            )
            test_db_session.add(listing)
        test_db_session.commit()

        scheduler = ScraperScheduler()

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # Only 50 should be processed (batch limit)
            assert mock_filter_agent.score_listing.call_count == 50

    async def test_handles_database_error(self, mock_filter_agent, mock_notifier):
        """Test that database errors are handled gracefully."""
        scheduler = ScraperScheduler()

        with (
            patch("src.scheduler.get_filter_agent", return_value=mock_filter_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
        ):
            # Simulate database error
            mock_get_session.side_effect = Exception("Database connection failed")

            # Should not raise
            await scheduler._score_and_notify_new_listings()

            # No scoring should have happened
            mock_filter_agent.score_listing.assert_not_called()


# ============================================================================
# Integration-style Tests
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
class TestScoreAndNotifyIntegration:
    """Integration-style tests for the complete scoring flow."""

    async def test_full_scoring_flow_with_mixed_scores(self, test_db_session, mock_notifier):
        """Test complete flow with listings that get different scores."""
        # Create listings
        listings = []
        for i in range(3):
            listing = Listing(
                external_id=f"mixed_{i}",
                source="idealista",
                title=f"Apartment {i}",
                url=f"https://idealista.com/mixed/{i}",
                price=1000 + (i * 100),
                is_active=True,
                ai_score=None,
                created_at=datetime.now(timezone.utc),
            )
            test_db_session.add(listing)
            listings.append(listing)
        test_db_session.commit()

        # Create agent that returns different scores
        scores = [90, 50, 75]  # High, Low, Medium
        call_idx = 0

        def variable_scoring(listing):
            nonlocal call_idx
            score = scores[call_idx]
            call_idx += 1
            return {
                "score": score,
                "reasoning": f"Score is {score}",
                "pros": ["Pro"],
                "cons": ["Con"],
                "red_flags": [],
            }

        variable_agent = MagicMock()
        variable_agent.score_listing = MagicMock(side_effect=variable_scoring)

        scheduler = ScraperScheduler()

        with (
            patch("src.scheduler.get_filter_agent", return_value=variable_agent),
            patch("src.scheduler.get_notifier", return_value=mock_notifier),
            patch("src.scheduler.get_db_session") as mock_get_session,
            patch("src.scheduler.settings") as mock_settings,
        ):
            mock_settings.NOTIFICATION_THRESHOLD = 70
            mock_get_session.return_value.__enter__ = MagicMock(return_value=test_db_session)
            mock_get_session.return_value.__exit__ = MagicMock(return_value=False)

            await scheduler._score_and_notify_new_listings()

            # 2 notifications should be sent (scores 90 and 75 are >= 70)
            assert mock_notifier.send_listing_notification.call_count == 2

            # All listings should be scored
            for listing in listings:
                test_db_session.refresh(listing)
                assert listing.ai_score is not None
