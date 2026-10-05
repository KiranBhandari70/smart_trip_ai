"""
SmartTrip AI - Haversine Distance Calculator

Calculates great-circle distance between two geographic coordinates.

This module is intentionally independent of:
- route selection
- transport mode
- transport pricing
- itinerary optimization

Those responsibilities belong to the higher transportation layers.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional


EARTH_RADIUS_KM = 6371.0088


class Haversine:
    """
    Calculate geographic distances using the Haversine formula.
    """

    def __init__(
        self,
        earth_radius_km: float = EARTH_RADIUS_KM,
    ) -> None:
        if earth_radius_km <= 0:
            raise ValueError(
                "earth_radius_km must be greater than 0."
            )

        self.earth_radius_km = float(
            earth_radius_km
        )

    # ==================================================================
    # BASIC DISTANCE
    # ==================================================================

    def distance(
        self,
        latitude1: float,
        longitude1: float,
        latitude2: float,
        longitude2: float,
    ) -> float:
        """
        Calculate the great-circle distance between two points.

        Returns:
            Distance in kilometres.
        """

        lat1 = math.radians(
            self._validate_coordinate(
                latitude1,
                "latitude1",
                -90,
                90,
            )
        )

        lon1 = math.radians(
            self._validate_coordinate(
                longitude1,
                "longitude1",
                -180,
                180,
            )
        )

        lat2 = math.radians(
            self._validate_coordinate(
                latitude2,
                "latitude2",
                -90,
                90,
            )
        )

        lon2 = math.radians(
            self._validate_coordinate(
                longitude2,
                "longitude2",
                -180,
                180,
            )
        )

        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1

        a = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1)
            * math.cos(lat2)
            * math.sin(delta_lon / 2) ** 2
        )

        # Numerical safety.
        a = min(
            1.0,
            max(0.0, a),
        )

        c = 2 * math.atan2(
            math.sqrt(a),
            math.sqrt(1 - a),
        )

        return self.earth_radius_km * c

    # ==================================================================
    # POINT DICTIONARIES
    # ==================================================================

    def distance_between_points(
        self,
        point_a: Dict[str, Any],
        point_b: Dict[str, Any],
        latitude_key: str = "latitude",
        longitude_key: str = "longitude",
    ) -> float:
        """
        Calculate distance between two dictionaries containing
        latitude and longitude.
        """

        latitude1 = self._get_coordinate(
            point_a,
            latitude_key,
        )

        longitude1 = self._get_coordinate(
            point_a,
            longitude_key,
        )

        latitude2 = self._get_coordinate(
            point_b,
            latitude_key,
        )

        longitude2 = self._get_coordinate(
            point_b,
            longitude_key,
        )

        return self.distance(
            latitude1,
            longitude1,
            latitude2,
            longitude2,
        )

    # ==================================================================
    # SEQUENTIAL ROUTE DISTANCE
    # ==================================================================

    def route_distance(
        self,
        points: Iterable[Dict[str, Any]],
        latitude_key: str = "latitude",
        longitude_key: str = "longitude",
    ) -> float:
        """
        Calculate the total distance through an ordered sequence
        of geographic points.

        Example:

            Hotel -> Attraction A -> Attraction B -> Hotel

        The distance of every consecutive segment is summed.
        """

        point_list = list(points)

        if len(point_list) < 2:
            return 0.0

        total_distance = 0.0

        for index in range(
            len(point_list) - 1
        ):
            total_distance += (
                self.distance_between_points(
                    point_list[index],
                    point_list[index + 1],
                    latitude_key=latitude_key,
                    longitude_key=longitude_key,
                )
            )

        return total_distance

    # ==================================================================
    # DISTANCE + TRAVEL TIME
    # ==================================================================

    def travel_time_minutes(
        self,
        distance_km: float,
        average_speed_kmh: float,
    ) -> float:
        """
        Estimate travel time from distance and average speed.

        This is an estimation layer only.

        Actual road routing will later be handled by the
        route matrix / maps integration.
        """

        if distance_km < 0:
            raise ValueError(
                "distance_km cannot be negative."
            )

        if average_speed_kmh <= 0:
            raise ValueError(
                "average_speed_kmh must be greater than 0."
            )

        return (
            distance_km
            / average_speed_kmh
            * 60.0
        )

    # ==================================================================
    # SEGMENT INFORMATION
    # ==================================================================

    def segment(
        self,
        from_point: Dict[str, Any],
        to_point: Dict[str, Any],
        average_speed_kmh: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Return structured information for one route segment.
        """

        distance_km = (
            self.distance_between_points(
                from_point,
                to_point,
            )
        )

        result = {
            "from": from_point,
            "to": to_point,
            "distance_km": round(
                distance_km,
                4,
            ),
        }

        if average_speed_kmh is not None:
            travel_time = (
                self.travel_time_minutes(
                    distance_km,
                    average_speed_kmh,
                )
            )

            result[
                "travel_time_minutes"
            ] = round(
                travel_time,
                2,
            )

        return result

    # ==================================================================
    # VALIDATION
    # ==================================================================

    @staticmethod
    def _validate_coordinate(
        value: Any,
        name: str,
        minimum: float,
        maximum: float,
    ) -> float:
        """
        Validate and convert a coordinate to float.
        """

        try:
            numeric_value = float(value)
        except (
            TypeError,
            ValueError,
        ) as exc:
            raise ValueError(
                f"{name} must be numeric. "
                f"Received: {value!r}"
            ) from exc

        if not math.isfinite(
            numeric_value
        ):
            raise ValueError(
                f"{name} must be finite. "
                f"Received: {value!r}"
            )

        if not (
            minimum
            <= numeric_value
            <= maximum
        ):
            raise ValueError(
                f"{name} must be between "
                f"{minimum} and {maximum}. "
                f"Received: {numeric_value}"
            )

        return numeric_value

    @classmethod
    def _get_coordinate(
        cls,
        point: Dict[str, Any],
        key: str,
    ) -> float:
        if not isinstance(
            point,
            dict,
        ):
            raise TypeError(
                "Point must be a dictionary."
            )

        if key not in point:
            raise KeyError(
                f"Missing coordinate: {key}"
            )

        return cls._validate_coordinate(
            point[key],
            key,
            -90 if key == "latitude" else -180,
            90 if key == "latitude" else 180,
        )


# ======================================================================
# CONVENIENCE FUNCTION
# ======================================================================

def haversine_distance(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float,
) -> float:
    """
    Convenience wrapper around Haversine.distance().
    """

    return Haversine().distance(
        latitude1,
        longitude1,
        latitude2,
        longitude2,
    )


# ======================================================================
# TEST
# ======================================================================

if __name__ == "__main__":

    print("=" * 80)
    print("SMARTTRIP AI - HAVERSINE DISTANCE TEST")
    print("=" * 80)

    haversine = Haversine()

    # --------------------------------------------------------------
    # Kathmandu -> Patan
    # --------------------------------------------------------------

    kathmandu = {
        "name": "Kathmandu",
        "latitude": 27.7172,
        "longitude": 85.3240,
    }

    patan = {
        "name": "Patan",
        "latitude": 27.6644,
        "longitude": 85.3188,
    }

    distance = haversine.distance_between_points(
        kathmandu,
        patan,
    )

    print("\n1. Kathmandu -> Patan")
    print("-" * 80)
    print(
        f"Distance: {distance:.4f} km"
    )

    # --------------------------------------------------------------
    # Route
    # --------------------------------------------------------------

    route = [
        {
            "name": "Kathmandu",
            "latitude": 27.7172,
            "longitude": 85.3240,
        },
        {
            "name": "Patan",
            "latitude": 27.6644,
            "longitude": 85.3188,
        },
        {
            "name": "Bhaktapur",
            "latitude": 27.6710,
            "longitude": 85.4298,
        },
    ]

    route_distance = (
        haversine.route_distance(
            route
        )
    )

    print("\n2. Complete Route")
    print("-" * 80)
    print(
        " -> ".join(
            point["name"]
            for point in route
        )
    )
    print(
        f"Total distance: "
        f"{route_distance:.4f} km"
    )

    # --------------------------------------------------------------
    # Travel time
    # --------------------------------------------------------------

    travel_time = (
        haversine.travel_time_minutes(
            distance_km=10.0,
            average_speed_kmh=25.0,
        )
    )

    print("\n3. Estimated Travel Time")
    print("-" * 80)
    print(
        f"Distance: 10.00 km"
    )
    print(
        f"Average speed: 25.00 km/h"
    )
    print(
        f"Travel time: "
        f"{travel_time:.2f} minutes"
    )

    # --------------------------------------------------------------
    # Segment
    # --------------------------------------------------------------

    segment = haversine.segment(
        kathmandu,
        patan,
        average_speed_kmh=25.0,
    )

    print("\n4. Segment")
    print("-" * 80)
    print(
        f"Distance: "
        f"{segment['distance_km']:.4f} km"
    )
    print(
        f"Travel time: "
        f"{segment['travel_time_minutes']:.2f} minutes"
    )

    print("\n" + "=" * 80)
    print("HAVERSINE TEST COMPLETED")
    print("=" * 80)