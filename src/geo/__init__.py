"""
Geolocation services for Lugar.

Provides geocoding, reverse geocoding, place search, and distance calculation
using multiple providers (Radar Maps, OpenStreetMap) with automatic failover.
"""

from src.geo.geo_provider import (
    calculate_distance,
    geocode,
    get_coordinates,
    reverse_geocode,
    search_nearby_places,
)


__all__ = [
    "calculate_distance",
    "geocode",
    "get_coordinates",
    "reverse_geocode",
    "search_nearby_places",
]
