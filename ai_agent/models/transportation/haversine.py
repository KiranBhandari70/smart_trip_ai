import math
from typing import Tuple


EARTH_RADIUS_KM = 6371.0088


def haversine_distance(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float,
) -> float:
    """
    Calculate the great-circle distance between two
    geographic coordinates using the Haversine formula.

    Returns:
        Distance in kilometres.
    """

    lat1 = math.radians(latitude1)
    lon1 = math.radians(longitude1)

    lat2 = math.radians(latitude2)
    lon2 = math.radians(longitude2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )

    return EARTH_RADIUS_KM * c


def coordinate_distance(
    point1: Tuple[float, float],
    point2: Tuple[float, float],
) -> float:
    """
    Calculate distance between two
    (latitude, longitude) tuples.
    """

    latitude1, longitude1 = point1
    latitude2, longitude2 = point2

    return haversine_distance(
        latitude1,
        longitude1,
        latitude2,
        longitude2,
    )


if __name__ == "__main__":

    print("=" * 70)
    print("SMARTTRIP AI - HAVERSINE DISTANCE TEST")
    print("=" * 70)

    # Same location
    same_location = haversine_distance(
        27.7172,
        85.3240,
        27.7172,
        85.3240,
    )

    print(
        f"\nSame location : {same_location:.4f} km"
    )

    # Approximately one degree of longitude
    # at the equator
    one_degree = haversine_distance(
        0.0,
        0.0,
        0.0,
        1.0,
    )

    print(
        f"1 degree longitude at equator : "
        f"{one_degree:.4f} km"
    )

    # Tuple interface
    tuple_distance = coordinate_distance(
        (27.7172, 85.3240),
        (28.2096, 83.9856),
    )

    print(
        f"Coordinate distance : "
        f"{tuple_distance:.4f} km"
    )

    print("\nHaversine calculation completed.")