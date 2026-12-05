# Haversine GPS distance calculator for Smart Trip AI.
# Computes the straight-line distance across the curved surface of the Earth
# between two latitude and longitude coordinates in kilometers.
# Used to measure how far attractions, hotels, or cities are from the traveler.

import math
from typing import Tuple


# Average radius of the Earth in kilometers used in the Haversine formula.
EARTH_RADIUS_KM = 6371.0088


# Calculates the great-circle distance in kilometers between two GPS points.
# Inputs: latitude1, longitude1, latitude2, longitude2 in decimal degrees.
# Returns: straight-line surface distance in kilometers as a float.
def haversine_distance(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float,
) -> float:

    # Convert both latitude and longitude pairs from degrees into radians for trigonometry.
    lat1 = math.radians(latitude1)
    lon1 = math.radians(longitude1)

    lat2 = math.radians(latitude2)
    lon2 = math.radians(longitude2)

    # Find the angular difference in latitude and longitude between the two points.
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    # Apply the Haversine formula to compute the square of half the chord length.
    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    # Clamp the value between 0 and 1 so tiny floating-point rounding never causes math errors.
    a = min(1.0, max(0.0, a))

    # Convert chord length into central angle in radians on the sphere.
    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )

    # Multiply the central angle by Earth's radius to get distance in kilometers.
    return EARTH_RADIUS_KM * c


# Convenience wrapper that accepts two (latitude, longitude) coordinate tuples.
# Inputs: point1 and point2 as (latitude, longitude) tuples.
# Returns: straight-line surface distance in kilometers as a float.
def coordinate_distance(
    point1: Tuple[float, float],
    point2: Tuple[float, float],
) -> float:

    # Unpack latitude and longitude from both coordinate tuples and call haversine_distance.
    latitude1, longitude1 = point1
    latitude2, longitude2 = point2

    return haversine_distance(
        latitude1,
        longitude1,
        latitude2,
        longitude2,
    )


# Quick self-test block when running this file directly from the terminal.
if __name__ == "__main__":

    print("=" * 70)
    print("SMARTTRIP AI - HAVERSINE DISTANCE TEST")
    print("=" * 70)

    same_location = haversine_distance(
        27.7172,
        85.3240,
        27.7172,
        85.3240,
    )

    print(
        f"\nSame location : {same_location:.4f} km"
    )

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

    tuple_distance = coordinate_distance(
        (27.7172, 85.3240),
        (28.2096, 83.9856),
    )

    print(
        f"Coordinate distance : "
        f"{tuple_distance:.4f} km"
    )

    print("\nHaversine calculation completed.")
