"""
Unified geolocation provider with automatic failover.

Provides a single interface for geocoding, reverse geocoding, place search,
and distance calculation with automatic failover between Radar and OSM.

Strategy:
- Try Radar first (high quality, 100K free/month)
- Fall back to OSM if Radar fails or quota exceeded
- Track usage and implement circuit breaker pattern
"""

import time
from enum import Enum
from typing import Any

from src.config import settings
from src.geo.osm_client import get_osm_client
from src.geo.radar_client import get_radar_client
from src.logging_config import get_logger


logger = get_logger("geo.provider")


class GeoProvider(str, Enum):
    """Geolocation provider options."""
    RADAR = "radar"
    OSM = "osm"
    AUTO = "auto"


class CircuitBreaker:
    """
    Circuit breaker for provider failover.

    If a provider fails repeatedly, temporarily disable it.
    """

    def __init__(self, failure_threshold: int = 5, timeout: int = 3600):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            timeout: Seconds to wait before trying again (default: 1 hour)
        """
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failures: dict[str, int] = {}
        self.opened_at: dict[str, float] = {}

    def record_failure(self, provider: str):
        """Record a failure for a provider."""
        self.failures[provider] = self.failures.get(provider, 0) + 1

        if self.failures[provider] >= self.failure_threshold:
            self.opened_at[provider] = time.time()
            logger.warning(
                "geo.circuit_breaker.opened",
                provider=provider,
                failures=self.failures[provider],
            )

    def record_success(self, provider: str):
        """Record a success for a provider (resets failures)."""
        self.failures[provider] = 0
        if provider in self.opened_at:
            del self.opened_at[provider]

    def is_available(self, provider: str) -> bool:
        """Check if provider is available (circuit is closed)."""
        if provider not in self.opened_at:
            return True

        # Check if timeout has passed
        elapsed = time.time() - self.opened_at[provider]
        if elapsed >= self.timeout:
            logger.info("geo.circuit_breaker.reset", provider=provider)
            del self.opened_at[provider]
            self.failures[provider] = 0
            return True

        return False


class GeoProviderManager:
    """
    Manages geolocation providers with automatic failover.

    Coordinates between Radar and OSM based on configuration and availability.
    """

    def __init__(self):
        """Initialize geo provider manager."""
        # Get configuration
        self.primary_provider = getattr(settings, "GEO_PROVIDER", "radar").lower()
        self.fallback_enabled = getattr(settings, "GEO_FALLBACK_ENABLED", True)

        # Initialize clients
        self.radar_client = get_radar_client()
        self.osm_client = get_osm_client()

        # Circuit breaker
        self.circuit_breaker = CircuitBreaker(failure_threshold=5, timeout=3600)

        # Request counters (for quota tracking)
        self.radar_requests = 0
        self.radar_quota_limit = getattr(settings, "GEO_RADAR_QUOTA_LIMIT", 95000)

        logger.info(
            "geo.provider.initialized",
            primary=self.primary_provider,
            fallback=self.fallback_enabled,
        )

    def _get_provider_order(self) -> list[str]:
        """
        Get provider order based on configuration and circuit breaker state.

        Returns:
            List of provider names in order to try
        """
        if self.primary_provider == "osm":
            providers = ["osm", "radar"] if self.fallback_enabled else ["osm"]
        elif self.primary_provider == "radar":
            # Check if Radar quota exceeded
            if self.radar_requests >= self.radar_quota_limit:
                logger.warning(
                    "geo.radar.quota_exceeded",
                    count=self.radar_requests,
                    limit=self.radar_quota_limit,
                )
                providers = ["osm", "radar"] if self.fallback_enabled else ["radar"]
            else:
                providers = ["radar", "osm"] if self.fallback_enabled else ["radar"]
        else:  # auto
            providers = ["radar", "osm"] if self.fallback_enabled else ["radar"]

        # Filter based on circuit breaker
        available_providers = [
            p for p in providers if self.circuit_breaker.is_available(p)
        ]

        if not available_providers:
            # All circuits open, try primary anyway
            logger.warning("geo.all_circuits_open", trying=providers[0])
            return [providers[0]]

        return available_providers

    async def _try_provider(
        self, provider: str, operation: str, **kwargs
    ) -> tuple[Any, bool]:
        """
        Try an operation with a specific provider.

        Args:
            provider: Provider name ('radar' or 'osm')
            operation: Operation name ('geocode', 'reverse_geocode', etc.)
            **kwargs: Operation parameters

        Returns:
            Tuple of (result, success)
        """
        client = self.radar_client if provider == "radar" else self.osm_client

        try:
            method = getattr(client, operation)
            result = await method(**kwargs)

            if result is None:
                # Operation returned None (not found, but not an error)
                self.circuit_breaker.record_success(provider)
                return None, True

            # Success
            self.circuit_breaker.record_success(provider)

            if provider == "radar":
                self.radar_requests += 1

            return result, True

        except Exception as e:
            logger.warning(
                "geo.provider.operation_failed",
                provider=provider,
                operation=operation,
                error=str(e),
            )
            self.circuit_breaker.record_failure(provider)
            return None, False

    async def geocode(self, address: str) -> dict[str, Any] | None:
        """
        Convert address to coordinates with automatic failover.

        Args:
            address: Address string

        Returns:
            Dict with address, latitude, longitude, neighborhood, city, postal_code
        """
        providers = self._get_provider_order()

        for provider in providers:
            logger.debug("geo.geocode.trying", provider=provider, address=address)
            result, success = await self._try_provider(
                provider, "geocode", address=address
            )

            if result is not None:
                # Add provider info to result
                result["provider"] = provider
                logger.info("geo.geocode.success", provider=provider, address=address)
                return result

            if not success and not self.fallback_enabled:
                # Failure and no fallback
                break

        logger.warning("geo.geocode.all_failed", address=address)
        return None

    async def reverse_geocode(
        self, latitude: float, longitude: float
    ) -> dict[str, Any] | None:
        """
        Convert coordinates to address with automatic failover.

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate

        Returns:
            Dict with address, neighborhood, city, postal_code
        """
        providers = self._get_provider_order()

        for provider in providers:
            logger.debug(
                "geo.reverse_geocode.trying",
                provider=provider,
                lat=latitude,
                lon=longitude,
            )
            result, success = await self._try_provider(
                provider, "reverse_geocode", latitude=latitude, longitude=longitude
            )

            if result is not None:
                result["provider"] = provider
                logger.info(
                    "geo.reverse_geocode.success",
                    provider=provider,
                    lat=latitude,
                    lon=longitude,
                )
                return result

            if not success and not self.fallback_enabled:
                break

        logger.warning("geo.reverse_geocode.all_failed", lat=latitude, lon=longitude)
        return None

    async def search_nearby_places(
        self,
        latitude: float,
        longitude: float,
        radius: int = 500,
        categories: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for nearby places with automatic failover.

        Args:
            latitude: Center point latitude
            longitude: Center point longitude
            radius: Search radius in meters
            categories: Category filters

        Returns:
            List of places
        """
        providers = self._get_provider_order()

        for provider in providers:
            logger.debug(
                "geo.search_places.trying",
                provider=provider,
                lat=latitude,
                lon=longitude,
                radius=radius,
            )
            result, success = await self._try_provider(
                provider,
                "search_nearby_places",
                latitude=latitude,
                longitude=longitude,
                radius=radius,
                categories=categories,
            )

            if result:  # Non-empty list
                logger.info(
                    "geo.search_places.success",
                    provider=provider,
                    found=len(result),
                )
                return result

            if not success and not self.fallback_enabled:
                break

        logger.warning("geo.search_places.all_failed", lat=latitude, lon=longitude)
        return []

    async def calculate_distance(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        mode: str = "foot",
    ) -> dict[str, Any] | None:
        """
        Calculate distance with automatic failover.

        Args:
            origin_lat: Origin latitude
            origin_lon: Origin longitude
            dest_lat: Destination latitude
            dest_lon: Destination longitude
            mode: Travel mode

        Returns:
            Dict with distance and duration info
        """
        providers = self._get_provider_order()

        for provider in providers:
            logger.debug(
                "geo.calculate_distance.trying",
                provider=provider,
                mode=mode,
            )
            result, success = await self._try_provider(
                provider,
                "calculate_distance",
                origin_lat=origin_lat,
                origin_lon=origin_lon,
                dest_lat=dest_lat,
                dest_lon=dest_lon,
                mode=mode,
            )

            if result is not None:
                result["provider"] = provider
                logger.info("geo.calculate_distance.success", provider=provider)
                return result

            if not success and not self.fallback_enabled:
                break

        logger.warning("geo.calculate_distance.all_failed")
        return None


# Singleton instance
_geo_manager: GeoProviderManager | None = None


def get_geo_manager() -> GeoProviderManager:
    """Get or create singleton geo provider manager."""
    global _geo_manager
    if _geo_manager is None:
        _geo_manager = GeoProviderManager()
    return _geo_manager


# Convenience functions for direct use
async def geocode(address: str) -> dict[str, Any] | None:
    """Geocode an address (convenience function)."""
    manager = get_geo_manager()
    return await manager.geocode(address)


async def reverse_geocode(
    latitude: float, longitude: float
) -> dict[str, Any] | None:
    """Reverse geocode coordinates (convenience function)."""
    manager = get_geo_manager()
    return await manager.reverse_geocode(latitude, longitude)


async def get_coordinates(address: str) -> tuple[float, float] | None:
    """
    Get coordinates from address (convenience function).

    Returns:
        Tuple of (latitude, longitude) or None
    """
    result = await geocode(address)
    if result:
        return (result["latitude"], result["longitude"])
    return None


async def search_nearby_places(
    latitude: float,
    longitude: float,
    radius: int = 500,
    categories: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Search nearby places (convenience function)."""
    manager = get_geo_manager()
    return await manager.search_nearby_places(latitude, longitude, radius, categories)


async def calculate_distance(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    mode: str = "foot",
) -> dict[str, Any] | None:
    """Calculate distance (convenience function)."""
    manager = get_geo_manager()
    return await manager.calculate_distance(
        origin_lat, origin_lon, dest_lat, dest_lon, mode
    )
