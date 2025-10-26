"""
Tests for geolocation services (OSM, Radar, unified provider).

Tests cover:
- OSM client (Nominatim, Overpass, OSRM)
- Radar client
- Unified geo provider with failover
- Circuit breaker pattern
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.geo.geo_provider import CircuitBreaker, GeoProviderManager
from src.geo.osm_client import OSMClient, get_osm_client
from src.geo.radar_client import RadarClient, get_radar_client


class TestOSMClient:
    """Tests for OpenStreetMap client."""

    @pytest.fixture
    def osm_client(self):
        """Create OSM client instance."""
        return OSMClient()

    @pytest.mark.asyncio
    async def test_geocode_success(self, osm_client, mocker):
        """Test successful address geocoding."""
        # Mock geopy Nominatim
        mock_location = MagicMock()
        mock_location.address = "Carrer de València, 123, Barcelona, Spain"
        mock_location.latitude = 41.3851
        mock_location.longitude = 2.1734
        mock_location.raw = {
            "address": {
                "suburb": "Eixample",
                "city": "Barcelona",
                "postcode": "08011",
            }
        }

        mocker.patch.object(
            osm_client.geolocator, "geocode", return_value=mock_location
        )

        result = await osm_client.geocode("Carrer de Valencia 123, Barcelona")

        assert result is not None
        assert result["address"] == "Carrer de València, 123, Barcelona, Spain"
        assert result["latitude"] == 41.3851
        assert result["longitude"] == 2.1734
        assert result["neighborhood"] == "Eixample"
        assert result["city"] == "Barcelona"
        assert result["postal_code"] == "08011"

    @pytest.mark.asyncio
    async def test_geocode_not_found(self, osm_client, mocker):
        """Test geocoding with no results."""
        mocker.patch.object(osm_client.geolocator, "geocode", return_value=None)

        result = await osm_client.geocode("Nonexistent Address 999")

        assert result is None

    @pytest.mark.asyncio
    async def test_reverse_geocode_success(self, osm_client, mocker):
        """Test successful reverse geocoding."""
        mock_location = MagicMock()
        mock_location.address = "Carrer de València, Eixample, Barcelona, Spain"
        mock_location.raw = {
            "address": {
                "suburb": "Eixample",
                "city": "Barcelona",
                "postcode": "08011",
            }
        }

        mocker.patch.object(
            osm_client.geolocator, "reverse", return_value=mock_location
        )

        result = await osm_client.reverse_geocode(41.3851, 2.1734)

        assert result is not None
        assert result["address"] == "Carrer de València, Eixample, Barcelona, Spain"
        assert result["neighborhood"] == "Eixample"
        assert result["city"] == "Barcelona"
        assert result["postal_code"] == "08011"

    @pytest.mark.asyncio
    async def test_calculate_distance_success(self, osm_client, mocker):
        """Test distance calculation with OSRM."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "code": "Ok",
            "routes": [{"distance": 1234.5, "duration": 900.0}],
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            result = await osm_client.calculate_distance(
                41.3851, 2.1734, 41.3954, 2.1609, mode="foot"
            )

        assert result is not None
        assert result["mode"] == "foot"
        assert result["distance_meters"] == 1234
        assert result["duration_seconds"] == 900
        assert "km" in result["distance_text"]
        assert "min" in result["duration_text"]

    @pytest.mark.asyncio
    async def test_rate_limiting(self, osm_client):
        """Test that rate limiter enforces 1 req/sec."""
        import time

        start = time.time()

        # Make 3 rapid calls (should be delayed)
        await osm_client.rate_limiter.wait()
        await osm_client.rate_limiter.wait()
        await osm_client.rate_limiter.wait()

        elapsed = time.time() - start

        # Should take at least 2 seconds (2 delays)
        assert elapsed >= 2.0


class TestRadarClient:
    """Tests for Radar Maps client."""

    @pytest.fixture
    def radar_client(self):
        """Create Radar client with mock API key."""
        return RadarClient(api_key="test_key")

    @pytest.mark.asyncio
    async def test_geocode_success(self, radar_client):
        """Test successful Radar geocoding."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "addresses": [
                {
                    "formattedAddress": "Carrer de València, 123, Barcelona",
                    "latitude": 41.3851,
                    "longitude": 2.1734,
                    "neighborhood": "Eixample",
                    "city": "Barcelona",
                    "postalCode": "08011",
                }
            ]
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            result = await radar_client.geocode("Carrer de Valencia 123, Barcelona")

        assert result is not None
        assert result["latitude"] == 41.3851
        assert result["longitude"] == 2.1734
        assert result["neighborhood"] == "Eixample"

    @pytest.mark.asyncio
    async def test_geocode_no_api_key(self):
        """Test geocoding without API key."""
        client = RadarClient(api_key=None)
        result = await client.geocode("Some Address")

        assert result is None

    @pytest.mark.asyncio
    async def test_search_nearby_places(self, radar_client):
        """Test Radar places search."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "places": [
                {
                    "name": "Passeig de Gràcia Metro",
                    "categories": ["public-transit", "subway"],
                    "distance": 230,
                    "location": {"coordinates": [2.1609, 41.3954]},
                },
                {
                    "name": "Mercadona",
                    "categories": ["grocery", "supermarket"],
                    "distance": 450,
                    "location": {"coordinates": [2.1700, 41.3900]},
                },
            ]
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            result = await radar_client.search_nearby_places(
                41.3851, 2.1734, radius=500, categories=["public-transit", "grocery"]
            )

        assert len(result) == 2
        assert result[0]["name"] == "Passeig de Gràcia Metro"
        assert result[0]["distance"] == 230
        assert result[1]["name"] == "Mercadona"


class TestCircuitBreaker:
    """Tests for circuit breaker pattern."""

    def test_initial_state_available(self):
        """Test circuit breaker starts in closed state."""
        cb = CircuitBreaker(failure_threshold=3, timeout=60)

        assert cb.is_available("radar")
        assert cb.is_available("osm")

    def test_opens_after_threshold(self):
        """Test circuit opens after failure threshold."""
        cb = CircuitBreaker(failure_threshold=3, timeout=60)

        # Record failures
        cb.record_failure("radar")
        cb.record_failure("radar")
        assert cb.is_available("radar")  # Still closed at 2 failures

        cb.record_failure("radar")
        assert not cb.is_available("radar")  # Opens at 3 failures

    def test_success_resets_failures(self):
        """Test success resets failure count."""
        cb = CircuitBreaker(failure_threshold=3, timeout=60)

        cb.record_failure("radar")
        cb.record_failure("radar")
        cb.record_success("radar")  # Reset

        assert cb.failures["radar"] == 0
        assert cb.is_available("radar")

    def test_timeout_resets_circuit(self):
        """Test circuit auto-resets after timeout."""
        cb = CircuitBreaker(failure_threshold=2, timeout=1)  # 1 second timeout

        # Open the circuit
        cb.record_failure("radar")
        cb.record_failure("radar")
        assert not cb.is_available("radar")

        # Wait for timeout
        import time

        time.sleep(1.1)

        # Circuit should be closed now
        assert cb.is_available("radar")


class TestGeoProviderManager:
    """Tests for unified geo provider with failover."""

    @pytest.fixture
    def geo_manager(self, mocker):
        """Create geo manager with mocked settings."""
        mocker.patch("src.geo.geo_provider.settings")
        mocker.patch.object(
            GeoProviderManager, "__init__", return_value=None
        )  # Skip __init__

        manager = GeoProviderManager()
        manager.primary_provider = "radar"
        manager.fallback_enabled = True
        manager.radar_requests = 0
        manager.radar_quota_limit = 100000
        manager.circuit_breaker = CircuitBreaker()

        # Mock clients
        manager.radar_client = MagicMock()
        manager.osm_client = MagicMock()

        return manager

    @pytest.mark.asyncio
    async def test_geocode_radar_success(self, geo_manager):
        """Test successful geocoding with Radar."""
        geo_manager.radar_client.geocode = AsyncMock(
            return_value={
                "latitude": 41.3851,
                "longitude": 2.1734,
                "address": "Test Address",
            }
        )

        result = await geo_manager.geocode("Test Address")

        assert result is not None
        assert result["provider"] == "radar"
        assert result["latitude"] == 41.3851
        assert geo_manager.radar_requests == 1

    @pytest.mark.asyncio
    async def test_geocode_failover_to_osm(self, geo_manager):
        """Test automatic failover from Radar to OSM."""
        # Radar fails
        geo_manager.radar_client.geocode = AsyncMock(side_effect=Exception("API Error"))

        # OSM succeeds
        geo_manager.osm_client.geocode = AsyncMock(
            return_value={
                "latitude": 41.3851,
                "longitude": 2.1734,
                "address": "Test Address",
            }
        )

        result = await geo_manager.geocode("Test Address")

        assert result is not None
        assert result["provider"] == "osm"
        assert geo_manager.radar_requests == 0  # Radar failed, no count

    @pytest.mark.asyncio
    async def test_quota_switches_to_osm(self, geo_manager):
        """Test automatic switch to OSM when Radar quota exceeded."""
        geo_manager.radar_requests = 95000
        geo_manager.radar_quota_limit = 95000

        geo_manager.osm_client.geocode = AsyncMock(
            return_value={"latitude": 41.3851, "longitude": 2.1734}
        )

        result = await geo_manager.geocode("Test Address")

        # Should use OSM first (quota exceeded)
        assert result is not None
        assert result["provider"] == "osm"

    @pytest.mark.asyncio
    async def test_search_places_with_failover(self, geo_manager):
        """Test place search with failover."""
        # Radar fails
        geo_manager.radar_client.search_nearby_places = AsyncMock(
            side_effect=Exception("Error")
        )

        # OSM succeeds
        geo_manager.osm_client.search_nearby_places = AsyncMock(
            return_value=[
                {"name": "Metro Station", "distance": 200},
                {"name": "Supermarket", "distance": 350},
            ]
        )

        result = await geo_manager.search_nearby_places(
            41.3851, 2.1734, radius=500
        )

        assert len(result) == 2
        assert result[0]["name"] == "Metro Station"


# Integration tests (mark with @pytest.mark.integration)
@pytest.mark.integration
class TestGeoIntegration:
    """Integration tests with real APIs (optional, slow)."""

    @pytest.mark.asyncio
    @pytest.mark.skipif(
        True, reason="Skipped by default to respect API rate limits"
    )
    async def test_osm_real_geocode(self):
        """Test real OSM geocoding (disabled by default)."""
        client = get_osm_client()
        result = await client.geocode("Sagrada Familia, Barcelona")

        assert result is not None
        assert 41.4 < result["latitude"] < 41.5
        assert 2.1 < result["longitude"] < 2.2

    @pytest.mark.asyncio
    @pytest.mark.skipif(
        True, reason="Skipped by default to respect API rate limits"
    )
    async def test_radar_real_geocode(self):
        """Test real Radar geocoding (disabled by default, requires API key)."""
        client = get_radar_client()
        if not client.api_key:
            pytest.skip("RADAR_SECRET_KEY not configured")

        result = await client.geocode("Sagrada Familia, Barcelona")

        assert result is not None
        assert result["latitude"] is not None
        assert result["longitude"] is not None
