"""
Radar Maps API client.

Provides geocoding, reverse geocoding, place search, and routing using Radar's API.
Requires RADAR_SECRET_KEY in environment.
"""

from typing import Any

import httpx

from src.config import settings
from src.logging_config import get_logger


logger = get_logger("geo.radar")


class RadarClient:
    """
    Radar Maps API client.

    Provides high-quality geocoding and location services.
    Free tier: 100,000 requests/month
    """

    def __init__(self, api_key: str | None = None):
        """
        Initialize Radar client.

        Args:
            api_key: Radar secret key (defaults to settings.RADAR_SECRET_KEY)
        """
        self.api_key = api_key or getattr(settings, "RADAR_SECRET_KEY", None)

        if not self.api_key:
            logger.warning("radar.client.no_api_key", message="RADAR_SECRET_KEY not set")

        self.base_url = "https://api.radar.io/v1"
        self.headers = {
            "Authorization": self.api_key or "",
            "Content-Type": "application/json",
        }

        logger.info("radar.client.initialized", has_api_key=bool(self.api_key))

    async def geocode(self, address: str) -> dict[str, Any] | None:
        """
        Convert address to coordinates (forward geocoding).

        Args:
            address: Address string (e.g., "Carrer de Valencia 123, Barcelona")

        Returns:
            Dict with address, latitude, longitude, neighborhood, city, postal_code
            or None if not found

        Example:
            result = await radar_client.geocode("Carrer de Valencia 123, Barcelona")
            # {
            #   "address": "Carrer de València, 123, Barcelona, Spain",
            #   "latitude": 41.3851,
            #   "longitude": 2.1734,
            #   "neighborhood": "Eixample",
            #   "city": "Barcelona",
            #   "postal_code": "08011"
            # }
        """
        if not self.api_key:
            logger.error("radar.geocode.no_api_key")
            return None

        try:
            url = f"{self.base_url}/geocode/forward"
            params = {"query": address}

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                data = response.json()

            addresses = data.get("addresses", [])
            if not addresses:
                logger.warning("radar.geocode.not_found", address=address)
                return None

            addr = addresses[0]
            result = {
                "address": addr.get("formattedAddress"),
                "latitude": addr.get("latitude"),
                "longitude": addr.get("longitude"),
                "neighborhood": addr.get("neighborhood"),
                "city": addr.get("city"),
                "postal_code": addr.get("postalCode"),
            }

            logger.info(
                "radar.geocode.success",
                address=address,
                lat=result["latitude"],
                lon=result["longitude"],
            )

            return result

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning("radar.geocode.rate_limit", address=address)
            elif e.response.status_code == 401:
                logger.error("radar.geocode.unauthorized", message="Invalid API key")
            else:
                logger.error("radar.geocode.http_error", status=e.response.status_code)
            return None

        except Exception as e:
            logger.error("radar.geocode.error", address=address, error=str(e))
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
            result = await radar_client.reverse_geocode(41.3851, 2.1734)
            # {
            #   "address": "Carrer de València, Eixample, Barcelona, Spain",
            #   "neighborhood": "Eixample",
            #   "city": "Barcelona",
            #   "postal_code": "08011"
            # }
        """
        if not self.api_key:
            logger.error("radar.reverse_geocode.no_api_key")
            return None

        try:
            url = f"{self.base_url}/geocode/reverse"
            params = {"coordinates": f"{latitude},{longitude}"}

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                data = response.json()

            addresses = data.get("addresses", [])
            if not addresses:
                logger.warning(
                    "radar.reverse_geocode.not_found", lat=latitude, lon=longitude
                )
                return None

            addr = addresses[0]
            result = {
                "address": addr.get("formattedAddress"),
                "neighborhood": addr.get("neighborhood"),
                "city": addr.get("city"),
                "postal_code": addr.get("postalCode"),
            }

            logger.info(
                "radar.reverse_geocode.success",
                lat=latitude,
                lon=longitude,
                address=result["address"],
            )

            return result

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning("radar.reverse_geocode.rate_limit", lat=latitude, lon=longitude)
            elif e.response.status_code == 401:
                logger.error("radar.reverse_geocode.unauthorized", message="Invalid API key")
            else:
                logger.error("radar.reverse_geocode.http_error", status=e.response.status_code)
            return None

        except Exception as e:
            logger.error(
                "radar.reverse_geocode.error",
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
        chains: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for nearby places using Radar Places API.

        Args:
            latitude: Center point latitude
            longitude: Center point longitude
            radius: Search radius in meters (default: 500)
            categories: Radar categories (e.g., ['public-transit', 'grocery'])
            chains: Chain names (e.g., ['mercadona', 'carrefour'])

        Returns:
            List of places with name, categories, distance, latitude, longitude

        Example:
            places = await radar_client.search_nearby_places(
                41.3851, 2.1734, radius=500, categories=['public-transit']
            )
            # [
            #   {
            #     "name": "Passeig de Gràcia",
            #     "categories": ["public-transit", "subway"],
            #     "distance": 230,
            #     "latitude": 41.3954,
            #     "longitude": 2.1609
            #   },
            #   ...
            # ]
        """
        if not self.api_key:
            logger.error("radar.search_places.no_api_key")
            return []

        try:
            url = f"{self.base_url}/search/places"
            params = {
                "near": f"{latitude},{longitude}",
                "radius": radius,
            }

            if categories:
                params["categories"] = ",".join(categories)

            if chains:
                params["chains"] = ",".join(chains)

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                data = response.json()

            places_data = data.get("places", [])
            places = []

            for place in places_data:
                coords = place.get("location", {}).get("coordinates", [])
                if len(coords) != 2:
                    continue

                lon, lat = coords

                places.append({
                    "name": place.get("name"),
                    "categories": place.get("categories", []),
                    "distance": int(place.get("distance", 0)),
                    "latitude": lat,
                    "longitude": lon,
                })

            # Sort by distance
            places.sort(key=lambda p: p["distance"])

            logger.info(
                "radar.search_places.success",
                lat=latitude,
                lon=longitude,
                radius=radius,
                found=len(places),
            )

            return places[:100]  # Limit to 100 results

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning("radar.search_places.rate_limit", lat=latitude, lon=longitude)
            elif e.response.status_code == 401:
                logger.error("radar.search_places.unauthorized", message="Invalid API key")
            else:
                logger.error("radar.search_places.http_error", status=e.response.status_code)
            return []

        except Exception as e:
            logger.error(
                "radar.search_places.error",
                lat=latitude,
                lon=longitude,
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
        Calculate distance and duration between two points using Radar.

        Args:
            origin_lat: Origin latitude
            origin_lon: Origin longitude
            dest_lat: Destination latitude
            dest_lon: Destination longitude
            mode: Travel mode ('foot', 'car', 'bike')

        Returns:
            Dict with mode, distance_meters, duration_seconds or None if no route

        Example:
            result = await radar_client.calculate_distance(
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
        if not self.api_key:
            logger.error("radar.calculate_distance.no_api_key")
            return None

        try:
            url = f"{self.base_url}/route/distance"
            params = {
                "origin": f"{origin_lat},{origin_lon}",
                "destination": f"{dest_lat},{dest_lon}",
                "modes": mode,
                "units": "metric",
            }

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params, headers=self.headers)
                response.raise_for_status()
                data = response.json()

            routes = data.get("routes", [])
            if not routes:
                logger.warning(
                    "radar.calculate_distance.no_route",
                    origin=(origin_lat, origin_lon),
                    dest=(dest_lat, dest_lon),
                )
                return None

            route = routes[0]
            distance_data = route.get("distance", {})
            duration_data = route.get("duration", {})

            result = {
                "mode": mode,
                "distance_meters": distance_data.get("value", 0),
                "distance_text": distance_data.get("text", ""),
                "duration_seconds": duration_data.get("value", 0),
                "duration_text": duration_data.get("text", ""),
            }

            logger.info(
                "radar.calculate_distance.success",
                mode=mode,
                distance=result["distance_meters"],
                duration=result["duration_seconds"],
            )

            return result

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning("radar.calculate_distance.rate_limit")
            elif e.response.status_code == 401:
                logger.error("radar.calculate_distance.unauthorized", message="Invalid API key")
            else:
                logger.error("radar.calculate_distance.http_error", status=e.response.status_code)
            return None

        except Exception as e:
            logger.error(
                "radar.calculate_distance.error",
                origin=(origin_lat, origin_lon),
                dest=(dest_lat, dest_lon),
                mode=mode,
                error=str(e),
            )
            return None


# Singleton instance
_radar_client: RadarClient | None = None


def get_radar_client() -> RadarClient:
    """Get or create singleton Radar client instance."""
    global _radar_client
    if _radar_client is None:
        _radar_client = RadarClient()
    return _radar_client
