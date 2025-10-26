"""
OpenStreetMap-based geolocation client.

Provides geocoding, reverse geocoding, place search, and routing using:
- Nominatim API (via geopy) for geocoding
- Overpass API for place search
- OSRM for distance/routing calculations

Free and unlimited, but respects OSM usage policies.
"""

import asyncio
import time
from typing import Any

import httpx
from geopy.geocoders import Nominatim
from overpass import API as OverpassAPI

from src.config import settings
from src.logging_config import get_logger


logger = get_logger("geo.osm")


class OSMRateLimiter:
    """
    Rate limiter for Nominatim API.

    Enforces 1 request per second to respect OSM usage policy.
    """

    def __init__(self, min_interval: float = 1.0):
        """
        Initialize rate limiter.

        Args:
            min_interval: Minimum seconds between requests (default: 1.0)
        """
        self.min_interval = min_interval
        self._last_request = 0.0
        self._lock = asyncio.Lock()

    async def wait(self):
        """Wait until enough time has passed since last request."""
        async with self._lock:
            elapsed = time.time() - self._last_request
            if elapsed < self.min_interval:
                wait_time = self.min_interval - elapsed
                logger.debug("osm.rate_limit.waiting", wait_time=wait_time)
                await asyncio.sleep(wait_time)
            self._last_request = time.time()


class OSMClient:
    """
    OpenStreetMap geolocation client.

    Provides free geocoding, place search, and routing using OSM services.
    """

    def __init__(self):
        """Initialize OSM client with Nominatim, Overpass, and OSRM."""
        # Nominatim geocoder (requires user agent)
        user_agent = getattr(settings, "OSM_USER_AGENT", "Lugar-Apartment-Finder/1.0")
        timeout = getattr(settings, "OSM_TIMEOUT_SECONDS", 5)

        self.geolocator = Nominatim(user_agent=user_agent, timeout=timeout)
        self.overpass = OverpassAPI(timeout=timeout)

        # OSRM base URL (public server or self-hosted)
        self.osrm_base_url = getattr(
            settings, "OSRM_BASE_URL", "https://router.project-osrm.org"
        )

        # Rate limiter (1 req/sec for Nominatim)
        self.rate_limiter = OSMRateLimiter(min_interval=1.0)

        logger.info("osm.client.initialized", user_agent=user_agent)

    async def geocode(self, address: str) -> dict[str, Any] | None:
        """
        Convert address to coordinates (forward geocoding).

        Args:
            address: Address string (e.g., "Carrer de Valencia 123, Barcelona")

        Returns:
            Dict with address, latitude, longitude, neighborhood, city, postal_code
            or None if not found

        Example:
            result = await osm_client.geocode("Carrer de Valencia 123, Barcelona")
            # {
            #   "address": "Carrer de València, 123, Barcelona, Spain",
            #   "latitude": 41.3851,
            #   "longitude": 2.1734,
            #   "neighborhood": "Eixample",
            #   "city": "Barcelona",
            #   "postal_code": "08011"
            # }
        """
        try:
            await self.rate_limiter.wait()

            # Run sync geocode in thread pool
            loop = asyncio.get_event_loop()
            location = await loop.run_in_executor(
                None, lambda: self.geolocator.geocode(address, addressdetails=True)
            )

            if not location:
                logger.warning("osm.geocode.not_found", address=address)
                return None

            # Extract address components
            raw = location.raw.get("address", {})

            result = {
                "address": location.address,
                "latitude": location.latitude,
                "longitude": location.longitude,
                "neighborhood": (
                    raw.get("suburb")
                    or raw.get("neighbourhood")
                    or raw.get("quarter")
                ),
                "city": raw.get("city") or raw.get("town") or raw.get("municipality"),
                "postal_code": raw.get("postcode"),
            }

            logger.info(
                "osm.geocode.success",
                address=address,
                lat=result["latitude"],
                lon=result["longitude"],
            )

            return result

        except Exception as e:
            logger.error("osm.geocode.error", address=address, error=str(e))
            return None

    async def reverse_geocode(
        self, latitude: float, longitude: float
    ) -> dict[str, Any] | None:
        """
        Convert coordinates to address (reverse geocoding).

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate

        Returns:
            Dict with address, neighborhood, city, postal_code or None if not found

        Example:
            result = await osm_client.reverse_geocode(41.3851, 2.1734)
            # {
            #   "address": "Carrer de València, Eixample, Barcelona, Spain",
            #   "neighborhood": "Eixample",
            #   "city": "Barcelona",
            #   "postal_code": "08011"
            # }
        """
        try:
            await self.rate_limiter.wait()

            # Run sync reverse in thread pool
            loop = asyncio.get_event_loop()
            location = await loop.run_in_executor(
                None,
                lambda: self.geolocator.reverse(
                    (latitude, longitude), addressdetails=True
                ),
            )

            if not location:
                logger.warning(
                    "osm.reverse_geocode.not_found", lat=latitude, lon=longitude
                )
                return None

            # Extract address components
            raw = location.raw.get("address", {})

            result = {
                "address": location.address,
                "neighborhood": (
                    raw.get("suburb")
                    or raw.get("neighbourhood")
                    or raw.get("quarter")
                ),
                "city": raw.get("city") or raw.get("town") or raw.get("municipality"),
                "postal_code": raw.get("postcode"),
            }

            logger.info(
                "osm.reverse_geocode.success",
                lat=latitude,
                lon=longitude,
                address=result["address"],
            )

            return result

        except Exception as e:
            logger.error(
                "osm.reverse_geocode.error",
                lat=latitude,
                lon=longitude,
                error=str(e),
            )
            return None

    async def search_nearby_places(
        self,
        latitude: float,
        longitude: float,
        radius: int = 500,
        categories: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for nearby places using Overpass API.

        Args:
            latitude: Center point latitude
            longitude: Center point longitude
            radius: Search radius in meters (default: 500)
            categories: OSM amenity types (e.g., ['subway', 'supermarket', 'park'])

        Returns:
            List of places with name, category, distance, latitude, longitude

        Example:
            places = await osm_client.search_nearby_places(
                41.3851, 2.1734, radius=500, categories=['subway', 'supermarket']
            )
            # [
            #   {
            #     "name": "Passeig de Gràcia",
            #     "category": "subway",
            #     "distance": 230,
            #     "latitude": 41.3954,
            #     "longitude": 2.1609
            #   },
            #   ...
            # ]
        """
        try:
            # Map common categories to OSM tags
            category_mapping = {
                "public-transit": "['railway'='subway']['railway'='station']",
                "subway": "['railway'='subway']",
                "metro": "['railway'='subway']",
                "bus": "['highway'='bus_stop']",
                "park": "['leisure'='park']",
                "grocery": "['shop'='supermarket']",
                "supermarket": "['shop'='supermarket']",
                "restaurant": "['amenity'='restaurant']",
                "cafe": "['amenity'='cafe']",
                "pharmacy": "['amenity'='pharmacy']",
                "hospital": "['amenity'='hospital']",
                "school": "['amenity'='school']",
            }

            # Build Overpass QL query
            if categories:
                # Build OR query for multiple categories
                category_queries = []
                for cat in categories:
                    mapped = category_mapping.get(cat.lower(), f"['amenity'='{cat}']")
                    category_queries.append(f"node{mapped}(around:{radius},{latitude},{longitude});")

                query = f"""
                [out:json][timeout:5];
                (
                  {chr(10).join(category_queries)}
                );
                out body;
                """
            else:
                # Get all amenities
                query = f"""
                [out:json][timeout:5];
                (
                  node['amenity'](around:{radius},{latitude},{longitude});
                );
                out body;
                """

            logger.debug("osm.search_places.query", query=query.strip())

            # Run query in thread pool (overpass is synchronous)
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, lambda: self.overpass.get(query, verbosity="body"))

            # Parse results
            places = []
            for element in response.get("features", []):
                props = element.get("properties", {})
                geom = element.get("geometry", {})

                if geom.get("type") != "Point":
                    continue

                coords = geom.get("coordinates", [])
                if len(coords) != 2:
                    continue

                lon, lat = coords

                # Calculate approximate distance (simple Euclidean)
                import math
                dx = (lon - longitude) * math.cos(math.radians(latitude)) * 111000
                dy = (lat - latitude) * 111000
                distance = int(math.sqrt(dx * dx + dy * dy))

                place = {
                    "name": props.get("name", "Unknown"),
                    "category": props.get("amenity") or props.get("shop") or props.get("leisure"),
                    "distance": distance,
                    "latitude": lat,
                    "longitude": lon,
                }

                places.append(place)

            # Sort by distance
            places.sort(key=lambda p: p["distance"])

            logger.info(
                "osm.search_places.success",
                lat=latitude,
                lon=longitude,
                radius=radius,
                found=len(places),
            )

            return places

        except Exception as e:
            logger.error(
                "osm.search_places.error",
                lat=latitude,
                lon=longitude,
                radius=radius,
                error=str(e),
            )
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
        Calculate distance and duration between two points using OSRM.

        Args:
            origin_lat: Origin latitude
            origin_lon: Origin longitude
            dest_lat: Destination latitude
            dest_lon: Destination longitude
            mode: Travel mode ('foot', 'car', 'bike')

        Returns:
            Dict with mode, distance_meters, duration_seconds or None if no route

        Example:
            result = await osm_client.calculate_distance(
                41.3851, 2.1734, 41.3954, 2.1609, mode='foot'
            )
            # {
            #   "mode": "foot",
            #   "distance_meters": 1234,
            #   "distance_text": "1.2 km",
            #   "duration_seconds": 900,
            #   "duration_text": "15 min"
            # }
        """
        try:
            # Map mode to OSRM profile
            mode_mapping = {
                "foot": "foot",
                "walk": "foot",
                "walking": "foot",
                "car": "car",
                "drive": "car",
                "driving": "car",
                "bike": "bike",
                "bicycle": "bike",
                "cycling": "bike",
            }

            profile = mode_mapping.get(mode.lower(), "foot")

            # Build OSRM route URL
            url = f"{self.osrm_base_url}/route/v1/{profile}/{origin_lon},{origin_lat};{dest_lon},{dest_lat}"
            params = {"overview": "false", "steps": "false"}

            # Use httpx for async HTTP
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

            if data.get("code") != "Ok" or not data.get("routes"):
                logger.warning(
                    "osm.calculate_distance.no_route",
                    origin=(origin_lat, origin_lon),
                    dest=(dest_lat, dest_lon),
                )
                return None

            route = data["routes"][0]
            distance = int(route["distance"])  # meters
            duration = int(route["duration"])  # seconds

            # Format human-readable text
            if distance < 1000:
                distance_text = f"{distance} m"
            else:
                distance_text = f"{distance / 1000:.1f} km"

            if duration < 60:
                duration_text = f"{duration} sec"
            else:
                duration_text = f"{duration // 60} min"

            result = {
                "mode": mode,
                "distance_meters": distance,
                "distance_text": distance_text,
                "duration_seconds": duration,
                "duration_text": duration_text,
            }

            logger.info(
                "osm.calculate_distance.success",
                mode=mode,
                distance=distance,
                duration=duration,
            )

            return result

        except Exception as e:
            logger.error(
                "osm.calculate_distance.error",
                origin=(origin_lat, origin_lon),
                dest=(dest_lat, dest_lon),
                mode=mode,
                error=str(e),
            )
            return None


# Singleton instance
_osm_client: OSMClient | None = None


def get_osm_client() -> OSMClient:
    """Get or create singleton OSM client instance."""
    global _osm_client
    if _osm_client is None:
        _osm_client = OSMClient()
    return _osm_client
