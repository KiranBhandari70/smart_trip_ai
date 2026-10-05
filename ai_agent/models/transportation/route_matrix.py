"""
SmartTrip AI - Route Matrix

Builds a pairwise distance/time matrix for itinerary locations.

Distance:
    Haversine straight-line distance.

Travel time:
    Estimated from distance / average speed.

Road-network routing can be added later through a maps provider
without changing the matrix interface.
"""

from __future__ import annotations

import os
import sys
from typing import Any, Dict, Iterable, List, Optional

# Allow direct execution:
# python models/transportation/route_matrix.py
CURRENT_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        CURRENT_DIR,
        "..",
        "..",
    )
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(
        0,
        PROJECT_ROOT,
    )

from models.transportation.haversine import (
    Haversine,
)


# ======================================================================
# DEFAULTS
# ======================================================================

DEFAULT_AVERAGE_SPEED_KMH = 25.0


class RouteMatrix:
    """
    Creates pairwise geographic distance and travel-time matrices.
    """

    def __init__(
        self,
        average_speed_kmh: float = DEFAULT_AVERAGE_SPEED_KMH,
        haversine: Optional[Haversine] = None,
    ) -> None:

        if average_speed_kmh <= 0:
            raise ValueError(
                "average_speed_kmh must be greater than 0."
            )

        self.average_speed_kmh = float(
            average_speed_kmh
        )

        self.haversine = (
            haversine
            if haversine is not None
            else Haversine()
        )

    # ==================================================================
    # BUILD MATRIX
    # ==================================================================

    def build(
        self,
        locations: Iterable[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Build a complete pairwise route matrix.

        Each location must contain:

            latitude
            longitude

        A name/id is recommended but not required.

        Returns:

            {
                "locations": [...],
                "distance_matrix_km": [...],
                "travel_time_matrix_minutes": [...],
                "segments": [...]
            }
        """

        location_list = list(
            locations
        )

        self._validate_locations(
            location_list
        )

        count = len(
            location_list
        )

        distance_matrix = [
            [0.0 for _ in range(count)]
            for _ in range(count)
        ]

        travel_time_matrix = [
            [0.0 for _ in range(count)]
            for _ in range(count)
        ]

        segments: List[Dict[str, Any]] = []

        for i in range(count):

            for j in range(
                i + 1,
                count,
            ):

                distance_km = (
                    self.haversine.distance_between_points(
                        location_list[i],
                        location_list[j],
                    )
                )

                travel_time_minutes = (
                    self.haversine.travel_time_minutes(
                        distance_km,
                        self.average_speed_kmh,
                    )
                )

                distance_matrix[i][j] = round(
                    distance_km,
                    4,
                )

                distance_matrix[j][i] = round(
                    distance_km,
                    4,
                )

                travel_time_matrix[i][j] = round(
                    travel_time_minutes,
                    2,
                )

                travel_time_matrix[j][i] = round(
                    travel_time_minutes,
                    2,
                )

                segments.append(
                    {
                        "from_index": i,
                        "to_index": j,
                        "from": self._get_name(
                            location_list[i],
                            i,
                        ),
                        "to": self._get_name(
                            location_list[j],
                            j,
                        ),
                        "distance_km": round(
                            distance_km,
                            4,
                        ),
                        "travel_time_minutes": round(
                            travel_time_minutes,
                            2,
                        ),
                    }
                )

        return {
            "locations": location_list,
            "distance_matrix_km": distance_matrix,
            "travel_time_matrix_minutes": travel_time_matrix,
            "average_speed_kmh": self.average_speed_kmh,
            "segments": segments,
        }

    # ==================================================================
    # DISTANCE MATRIX ONLY
    # ==================================================================

    def distance_matrix(
        self,
        locations: Iterable[Dict[str, Any]],
    ) -> List[List[float]]:
        """
        Return only the pairwise distance matrix.
        """

        result = self.build(
            locations
        )

        return result[
            "distance_matrix_km"
        ]

    # ==================================================================
    # TRAVEL TIME MATRIX ONLY
    # ==================================================================

    def travel_time_matrix(
        self,
        locations: Iterable[Dict[str, Any]],
    ) -> List[List[float]]:
        """
        Return only the pairwise travel-time matrix.
        """

        result = self.build(
            locations
        )

        return result[
            "travel_time_matrix_minutes"
        ]

    # ==================================================================
    # ROUTE CALCULATION
    # ==================================================================

    def calculate_route(
        self,
        locations: List[Dict[str, Any]],
        route_indices: List[int],
    ) -> Dict[str, Any]:
        """
        Calculate total distance and travel time for a specific
        ordered route.

        Example:

            route_indices = [0, 2, 1, 3]

        means:

            location 0 -> location 2 -> location 1 -> location 3
        """

        if not route_indices:
            return {
                "route": [],
                "total_distance_km": 0.0,
                "total_travel_time_minutes": 0.0,
                "segments": [],
            }

        matrix = self.build(
            locations
        )

        distance_matrix = matrix[
            "distance_matrix_km"
        ]

        time_matrix = matrix[
            "travel_time_matrix_minutes"
        ]

        self._validate_route_indices(
            route_indices,
            len(locations),
        )

        total_distance = 0.0
        total_time = 0.0

        route_segments = []

        for position in range(
            len(route_indices) - 1
        ):

            from_index = route_indices[
                position
            ]

            to_index = route_indices[
                position + 1
            ]

            distance = distance_matrix[
                from_index
            ][
                to_index
            ]

            travel_time = time_matrix[
                from_index
            ][
                to_index
            ]

            total_distance += distance
            total_time += travel_time

            route_segments.append(
                {
                    "from_index": from_index,
                    "to_index": to_index,
                    "from": self._get_name(
                        locations[from_index],
                        from_index,
                    ),
                    "to": self._get_name(
                        locations[to_index],
                        to_index,
                    ),
                    "distance_km": distance,
                    "travel_time_minutes": travel_time,
                }
            )

        return {
            "route": [
                self._get_name(
                    locations[index],
                    index,
                )
                for index in route_indices
            ],
            "route_indices": route_indices,
            "total_distance_km": round(
                total_distance,
                4,
            ),
            "total_travel_time_minutes": round(
                total_time,
                2,
            ),
            "segments": route_segments,
        }

    # ==================================================================
    # HELPERS
    # ==================================================================

    @staticmethod
    def _get_name(
        location: Dict[str, Any],
        index: int,
    ) -> str:

        for key in (
            "name",
            "attraction_name",
            "destination_name",
            "hotel_name",
            "location_name",
            "title",
        ):

            value = location.get(
                key
            )

            if value:
                return str(
                    value
                )

        return f"Location {index + 1}"

    @staticmethod
    def _validate_locations(
        locations: List[Dict[str, Any]],
    ) -> None:

        for index, location in enumerate(
            locations
        ):

            if not isinstance(
                location,
                dict,
            ):
                raise TypeError(
                    f"Location {index} must "
                    f"be a dictionary."
                )

            if "latitude" not in location:
                raise KeyError(
                    f"Location {index} is "
                    f"missing latitude."
                )

            if "longitude" not in location:
                raise KeyError(
                    f"Location {index} is "
                    f"missing longitude."
                )

            # Let Haversine perform the
            # actual coordinate validation.
            Haversine._validate_coordinate(
                location["latitude"],
                f"locations[{index}].latitude",
                -90,
                90,
            )

            Haversine._validate_coordinate(
                location["longitude"],
                f"locations[{index}].longitude",
                -180,
                180,
            )

    @staticmethod
    def _validate_route_indices(
        route_indices: List[int],
        location_count: int,
    ) -> None:

        for index in route_indices:

            if not isinstance(
                index,
                int,
            ):
                raise TypeError(
                    "Route indices must "
                    "be integers."
                )

            if (
                index < 0
                or index >= location_count
            ):
                raise IndexError(
                    f"Route index {index} "
                    f"is outside the available "
                    f"locations."
                )


# ======================================================================
# TEST
# ======================================================================

if __name__ == "__main__":

    print("=" * 90)
    print("SMARTTRIP AI - ROUTE MATRIX TEST")
    print("=" * 90)

    locations = [
        {
            "id": "LOC001",
            "name": "Kathmandu",
            "latitude": 27.7172,
            "longitude": 85.3240,
        },
        {
            "id": "LOC002",
            "name": "Patan",
            "latitude": 27.6644,
            "longitude": 85.3188,
        },
        {
            "id": "LOC003",
            "name": "Bhaktapur",
            "latitude": 27.6710,
            "longitude": 85.4298,
        },
        {
            "id": "LOC004",
            "name": "Boudhanath",
            "latitude": 27.7215,
            "longitude": 85.3620,
        },
    ]

    route_matrix = RouteMatrix(
        average_speed_kmh=25.0
    )

    # --------------------------------------------------------------
    # BUILD MATRIX
    # --------------------------------------------------------------

    result = route_matrix.build(
        locations
    )

    print("\n1. LOCATIONS")
    print("-" * 90)

    for index, location in enumerate(
        locations
    ):
        print(
            f"{index}: "
            f"{location['name']} "
            f"({location['latitude']}, "
            f"{location['longitude']})"
        )

    # --------------------------------------------------------------
    # DISTANCE MATRIX
    # --------------------------------------------------------------

    print("\n2. DISTANCE MATRIX (KM)")
    print("-" * 90)

    names = [
        location["name"]
        for location in locations
    ]

    print(
        f"{'':15}",
        end="",
    )

    for name in names:
        print(
            f"{name[:12]:>15}",
            end="",
        )

    print()

    for i, row in enumerate(
        result["distance_matrix_km"]
    ):

        print(
            f"{names[i][:15]:15}",
            end="",
        )

        for value in row:
            print(
                f"{value:15.4f}",
                end="",
            )

        print()

    # --------------------------------------------------------------
    # TRAVEL TIME MATRIX
    # --------------------------------------------------------------

    print("\n3. TRAVEL TIME MATRIX (MINUTES)")
    print("-" * 90)

    print(
        f"{'':15}",
        end="",
    )

    for name in names:
        print(
            f"{name[:12]:>15}",
            end="",
        )

    print()

    for i, row in enumerate(
        result["travel_time_matrix_minutes"]
    ):

        print(
            f"{names[i][:15]:15}",
            end="",
        )

        for value in row:
            print(
                f"{value:15.2f}",
                end="",
            )

        print()

    # --------------------------------------------------------------
    # ROUTE
    # --------------------------------------------------------------

    route_indices = [
        0,
        1,
        3,
        2,
    ]

    route = (
        route_matrix.calculate_route(
            locations,
            route_indices,
        )
    )

    print("\n4. ROUTE")
    print("-" * 90)

    print(
        " -> ".join(
            route["route"]
        )
    )

    print(
        f"Total distance       : "
        f"{route['total_distance_km']:.4f} km"
    )

    print(
        f"Total travel time    : "
        f"{route['total_travel_time_minutes']:.2f} minutes"
    )

    print("\nSegments:")

    for segment in route["segments"]:

        print(
            f"  {segment['from']} "
            f"-> {segment['to']} | "
            f"{segment['distance_km']:.4f} km | "
            f"{segment['travel_time_minutes']:.2f} min"
        )

    print("\n" + "=" * 90)
    print("ROUTE MATRIX TEST COMPLETED")
    print("=" * 90)