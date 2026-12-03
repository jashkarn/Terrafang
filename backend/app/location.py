"""
GPS Location Generator for Wildlife Detection Alerts.
Generates location data for detections based on configured camera coordinates.
Used in alert messages to provide location context for field responders.
"""

import random
from math import radians, cos
from .config import settings


def get_camera_location() -> tuple:
    """Get the configured camera GPS location."""
    lat = float(settings.GPS_LATITUDE) if settings.GPS_LATITUDE else 0.0
    lon = float(settings.GPS_LONGITUDE) if settings.GPS_LONGITUDE else 0.0
    return lat, lon


def generate_nearby_location(lat: float, lon: float, max_distance_km: float = 2.0) -> tuple:
    """
    Generate a random GPS coordinate near the given location.
    Simulates approximate position within camera coverage area.

    Args:
        lat: Base latitude
        lon: Base longitude
        max_distance_km: Maximum distance from base (camera coverage radius)

    Returns:
        (latitude, longitude) tuple
    """
    earth_radius_km = 6371.0

    lat_diff = max_distance_km / earth_radius_km
    lon_diff = max_distance_km / (earth_radius_km * cos(radians(lat))) if lat != 0 else max_distance_km / earth_radius_km

    new_lat = lat + random.uniform(-lat_diff, lat_diff)
    new_lon = lon + random.uniform(-lon_diff, lon_diff)

    return round(new_lat, 6), round(new_lon, 6)


def get_detection_location(camera_id: str = "default") -> dict:
    """
    Get GPS location data for a detection event.
    Uses configured camera location + small random offset to simulate
    approximate position within the camera's field of view.

    Returns:
        dict with latitude, longitude, and formatted location string
    """
    base_lat, base_lon = get_camera_location()

    if base_lat == 0.0 and base_lon == 0.0:
        # No GPS configured - return empty
        return {
            "latitude": None,
            "longitude": None,
            "location_str": "Location not configured",
            "map_url": None,
        }

    # Generate nearby position (within 2km of camera)
    det_lat, det_lon = generate_nearby_location(base_lat, base_lon, max_distance_km=2.0)

    return {
        "latitude": det_lat,
        "longitude": det_lon,
        "location_str": f"Lat: {det_lat}, Lon: {det_lon}",
        "map_url": f"https://www.google.com/maps?q={det_lat},{det_lon}",
    }


def format_alert_location(species: str, threat_level: str, confidence: float, camera_id: str = "default") -> str:
    """
    Format a complete alert message with location for SMS/WhatsApp.

    Returns:
        Formatted alert message string with GPS coordinates and map link
    """
    location = get_detection_location(camera_id)
    timestamp_str = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if location["latitude"] is None:
        location_info = "Location: Not configured"
        map_link = ""
    else:
        location_info = f"Location: {location['location_str']}"
        map_link = f"\nMap: {location['map_url']}"

    # Build alert message based on detection type
    if species == "poacher":
        alert_type = "POACHER/TRESPASSER ALERT"
        description = "Human detected in protected wildlife zone. Possible poaching/logging/trespassing activity."
    elif species == "vehicle":
        alert_type = "UNAUTHORIZED VEHICLE ALERT"
        description = "Vehicle detected in restricted wildlife area."
    elif species == "fire":
        alert_type = "WILDFIRE ALERT"
        description = "Fire/smoke detected in wildlife zone. Immediate response required."
    else:
        alert_type = "WILDLIFE ALERT"
        description = f"{species.title()} detected with {threat_level} threat level."

    message = (
        f"🚨 {alert_type}\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"Species: {species.title()}\n"
        f"Confidence: {confidence:.0%}\n"
        f"Threat: {threat_level.upper()}\n"
        f"Time: {timestamp_str}\n"
        f"{location_info}{map_link}\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"{description}"
    )

    return message
