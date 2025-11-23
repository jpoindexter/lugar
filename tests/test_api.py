"""Tests for FastAPI API endpoints."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """Create test client with mocked database."""
    with patch("src.main.health_check", return_value=True):
        with TestClient(app) as client:
            yield client


class TestRootEndpoint:
    """Tests for root endpoint."""

    def test_root_returns_api_info(self, client):
        """Test root endpoint returns API information."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Lugar API"
        assert "version" in data
        assert data["docs"] == "/docs"


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_healthy(self, client):
        """Test health endpoint when database is connected."""
        with patch("src.main.health_check", return_value=True):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"

    def test_health_unhealthy(self, client):
        """Test health endpoint when database is disconnected returns 503."""
        with patch("src.main.health_check", return_value=False):
            response = client.get("/health")

        assert response.status_code == 503
        data = response.json()["detail"]
        assert data["status"] == "unhealthy"
        assert data["database"] == "disconnected"


class TestConfigEndpoint:
    """Tests for config endpoint."""

    def test_config_returns_summary(self, client):
        """Test config endpoint returns configuration summary."""
        with patch("src.main.get_config_summary") as mock_config:
            mock_config.return_value = {
                "environment": "development",
                "ai_provider": "lm_studio",
            }
            response = client.get("/config")

        assert response.status_code == 200
        data = response.json()
        assert "environment" in data


class TestListingsEndpoint:
    """Tests for listings endpoint."""

    def test_list_listings_empty(self, client):
        """Test listing endpoint with no listings."""
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.all.return_value = []
        mock_query.count.return_value = 0
        mock_session.query.return_value = mock_query

        with patch("src.main.get_db_session") as mock_db:
            mock_db.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db.return_value.__exit__ = MagicMock(return_value=False)
            response = client.get("/listings")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["count"] == 0
        assert data["listings"] == []

    def test_list_listings_with_filters(self, client):
        """Test listing endpoint with query parameters."""
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.all.return_value = []
        mock_query.count.return_value = 0
        mock_session.query.return_value = mock_query

        with patch("src.main.get_db_session") as mock_db:
            mock_db.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db.return_value.__exit__ = MagicMock(return_value=False)
            response = client.get("/listings?limit=10&offset=5&min_score=80")

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 10
        assert data["offset"] == 5

    def test_list_listings_validation_errors(self, client):
        """Test listing endpoint parameter validation."""
        # Test limit too high
        response = client.get("/listings?limit=200")
        assert response.status_code == 422

        # Test negative offset
        response = client.get("/listings?offset=-1")
        assert response.status_code == 422

        # Test min_score out of range
        response = client.get("/listings?min_score=150")
        assert response.status_code == 422

    def test_list_listings_database_error(self, client):
        """Test listing endpoint handles database errors."""
        with patch("src.main.get_db_session") as mock_db:
            mock_db.return_value.__enter__ = MagicMock(
                side_effect=Exception("Database error")
            )
            response = client.get("/listings")

        assert response.status_code == 500
        assert "Failed to fetch listings" in response.json()["detail"]


class TestGetListingEndpoint:
    """Tests for single listing endpoint."""

    def test_get_listing_not_found(self, client):
        """Test getting non-existent listing returns 404."""
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None
        mock_session.query.return_value = mock_query

        with patch("src.main.get_db_session") as mock_db:
            mock_db.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db.return_value.__exit__ = MagicMock(return_value=False)
            response = client.get("/listings/999")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    def test_get_listing_database_error(self, client):
        """Test getting listing handles database errors."""
        with patch("src.main.get_db_session") as mock_db:
            mock_db.return_value.__enter__ = MagicMock(
                side_effect=Exception("Database error")
            )
            response = client.get("/listings/1")

        assert response.status_code == 500


class TestStatsEndpoint:
    """Tests for statistics endpoint."""

    def test_stats_returns_statistics(self, client):
        """Test stats endpoint returns statistics."""
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_query.count.return_value = 100
        mock_query.filter.return_value = mock_query
        mock_session.query.return_value = mock_query

        with patch("src.main.get_db_session") as mock_db:
            mock_db.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db.return_value.__exit__ = MagicMock(return_value=False)
            response = client.get("/stats")

        assert response.status_code == 200
        data = response.json()
        assert "total_listings" in data
        assert "score_distribution" in data


class TestMetricsEndpoint:
    """Tests for Prometheus metrics endpoint."""

    def test_metrics_returns_prometheus_format(self, client):
        """Test metrics endpoint returns Prometheus format."""
        response = client.get("/metrics")

        assert response.status_code == 200
        assert "text/plain" in response.headers["content-type"]
