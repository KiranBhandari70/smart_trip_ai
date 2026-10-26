"""Validated geographic distance helpers."""

import math
from utils.constants import EARTH_RADIUS_KM


def haversine_km(latitude1, longitude1, latitude2, longitude2) -> float:
    values = (latitude1, longitude1, latitude2, longitude2)
    try:
        lat1, lon1, lat2, lon2 = (float(value) for value in values)
    except (TypeError, ValueError) as exc:
        raise ValueError("Coordinates must be finite numbers.") from exc
    if not all(math.isfinite(value) for value in (lat1, lon1, lat2, lon2)):
        raise ValueError("Coordinates must be finite numbers.")
    if not -90 <= lat1 <= 90 or not -90 <= lat2 <= 90:
        raise ValueError("Latitude must be between -90 and 90 degrees.")
    if not -180 <= lon1 <= 180 or not -180 <= lon2 <= 180:
        raise ValueError("Longitude must be between -180 and 180 degrees.")
    lat1, lat2 = math.radians(lat1), math.radians(lat2)
    dlat = lat2 - lat1
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return EARTH_RADIUS_KM * 2 * math.atan2(math.sqrt(min(1.0, a)), math.sqrt(max(0.0, 1 - a)))


def coordinate_distance(point1, point2) -> float:
    if len(point1) != 2 or len(point2) != 2:
        raise ValueError("Coordinates must be (latitude, longitude) pairs.")
    return haversine_km(*point1, *point2)
