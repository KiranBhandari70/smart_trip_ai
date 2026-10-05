"""
SmartTrip AI - Beam Search Transportation Optimizer

Finds an efficient travel order for itinerary locations using
Beam Search over the Route Matrix.

Pipeline:

    Itinerary GA
        ↓
    Location List
        ↓
    Route Matrix
        ↓
    Beam Search
        ↓
    Optimized Travel Order
"""

from __future__ import annotations

import os
import sys
from typing import Any, Dict, List, Optional, Tuple


# ======================================================================
# PATH SETUP
# ======================================================================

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


from models.transportation.route_matrix import (
    RouteMatrix,
)


# ======================================================================
# DEFAULTS
# ======================================================================

DEFAULT_BEAM_WIDTH = 5


class BeamSearch:
    """
    Beam Search optimizer for itinerary travel ordering.

    The algorithm searches possible permutations incrementally
    instead of evaluating every possible permutation.

    Example:

        A -> B -> C -> D

    Beam Search evaluates partial routes such as:

        A -> B
        A -> C
        A -> D

    and retains only the best candidates according to beam_width.
    """

    def __init__(
        self,
        beam_width: int = DEFAULT_BEAM_WIDTH,
        route_matrix: Optional[RouteMatrix] = None,
    ) -> None:

        if beam_width <= 0:
            raise ValueError(
                "beam_width must be greater than 0."
            )

        self.beam_width = int(
            beam_width
        )

        self.route_matrix = (
            route_matrix
            if route_matrix is not None
            else RouteMatrix()
        )

    # ==================================================================
    # MAIN SEARCH
    # ==================================================================

    def search(
        self,
        locations: List[Dict[str, Any]],
        start_index: int = 0,
        end_index: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Find an efficient ordering of locations.

        Parameters
        ----------
        locations:
            List of itinerary locations.

        start_index:
            Location where the route starts.

        end_index:
            Optional required final location.

            If None, the route can finish at any location.

        Returns
        -------
        Dict containing:

            route
            route_indices
            total_distance_km
            total_travel_time_minutes
            segments
            beam_width
        """

        if not locations:
            return self._empty_result()

        if len(locations) == 1:

            return {
                "route": [
                    self._get_name(
                        locations[0],
                        0,
                    )
                ],
                "route_indices": [0],
                "total_distance_km": 0.0,
                "total_travel_time_minutes": 0.0,
                "segments": [],
                "beam_width": self.beam_width,
            }

        self._validate_indices(
            locations,
            start_index,
            end_index,
        )

        matrix = self.route_matrix.build(
            locations
        )

        distance_matrix = matrix[
            "distance_matrix_km"
        ]

        time_matrix = matrix[
            "travel_time_matrix_minutes"
        ]

        location_count = len(
            locations
        )

        # --------------------------------------------------------------
        # Each beam state:
        #
        # {
        #     "route": [0, 2, 1],
        #     "distance": 10.5,
        #     "time": 25.2
        # }
        # --------------------------------------------------------------

        beam = [
            {
                "route": [start_index],
                "distance": 0.0,
                "time": 0.0,
            }
        ]

        remaining_count = (
            location_count - 1
        )

        # --------------------------------------------------------------
        # Expand partial routes one level at a time.
        # --------------------------------------------------------------

        for _ in range(
            remaining_count
        ):

            candidates = []

            for state in beam:

                current_route = state[
                    "route"
                ]

                current_index = current_route[
                    -1
                ]

                visited = set(
                    current_route
                )

                for next_index in range(
                    location_count
                ):

                    if next_index in visited:
                        continue

                    new_distance = (
                        state["distance"]
                        + distance_matrix[
                            current_index
                        ][
                            next_index
                        ]
                    )

                    new_time = (
                        state["time"]
                        + time_matrix[
                            current_index
                        ][
                            next_index
                        ]
                    )

                    new_route = (
                        current_route
                        + [next_index]
                    )

                    candidates.append(
                        {
                            "route": new_route,
                            "distance": new_distance,
                            "time": new_time,
                        }
                    )

            # ----------------------------------------------------------
            # Keep only the best beam_width candidates.
            # ----------------------------------------------------------

            candidates.sort(
                key=self._state_score
            )

            beam = candidates[
                : self.beam_width
            ]

        # --------------------------------------------------------------
        # Select final route.
        # --------------------------------------------------------------

        complete_routes = beam

        if end_index is not None:

            valid_end_routes = [
                state
                for state in complete_routes
                if state["route"][-1]
                == end_index
            ]

            if valid_end_routes:

                complete_routes = (
                    valid_end_routes
                )

            else:
                # If the required endpoint was not
                # retained by the beam, run a
                # constrained search.
                return self._search_with_required_end(
                    locations,
                    start_index,
                    end_index,
                    distance_matrix,
                    time_matrix,
                )

        best = min(
            complete_routes,
            key=self._state_score,
        )

        return self._build_result(
            locations,
            best,
        )

    # ==================================================================
    # REQUIRED ENDPOINT SEARCH
    # ==================================================================

    def _search_with_required_end(
        self,
        locations: List[Dict[str, Any]],
        start_index: int,
        end_index: int,
        distance_matrix: List[List[float]],
        time_matrix: List[List[float]],
    ) -> Dict[str, Any]:
        """
        Beam Search variant where the final location is fixed.

        The end location is not allowed to appear before
        the final step.
        """

        location_count = len(
            locations
        )

        beam = [
            {
                "route": [start_index],
                "distance": 0.0,
                "time": 0.0,
            }
        ]

        for depth in range(
            location_count - 1
        ):

            candidates = []

            final_step = (
                depth
                == location_count - 2
            )

            for state in beam:

                current_index = state[
                    "route"
                ][-1]

                visited = set(
                    state["route"]
                )

                for next_index in range(
                    location_count
                ):

                    if next_index in visited:
                        continue

                    # End point must be the final
                    # location.
                    if (
                        next_index == end_index
                        and not final_step
                    ):
                        continue

                    new_route = (
                        state["route"]
                        + [next_index]
                    )

                    new_distance = (
                        state["distance"]
                        + distance_matrix[
                            current_index
                        ][
                            next_index
                        ]
                    )

                    new_time = (
                        state["time"]
                        + time_matrix[
                            current_index
                        ][
                            next_index
                        ]
                    )

                    candidates.append(
                        {
                            "route": new_route,
                            "distance": new_distance,
                            "time": new_time,
                        }
                    )

            if not candidates:
                break

            candidates.sort(
                key=self._state_score
            )

            beam = candidates[
                : self.beam_width
            ]

        valid_routes = [
            state
            for state in beam
            if state["route"][-1]
            == end_index
        ]

        if not valid_routes:
            raise ValueError(
                "Unable to construct a route "
                "ending at the requested end_index."
            )

        best = min(
            valid_routes,
            key=self._state_score,
        )

        return self._build_result(
            locations,
            best,
        )

    # ==================================================================
    # SCORE
    # ==================================================================

    @staticmethod
    def _state_score(
        state: Dict[str, Any],
    ) -> Tuple[float, float]:
        """
        Sort primarily by distance and secondarily
        by travel time.
        """

        return (
            float(state["distance"]),
            float(state["time"]),
        )

    # ==================================================================
    # RESULT BUILDER
    # ==================================================================

    def _build_result(
        self,
        locations: List[Dict[str, Any]],
        state: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Convert an internal Beam Search state into
        the public transportation result.
        """

        route_indices = state[
            "route"
        ]

        route_result = (
            self.route_matrix.calculate_route(
                locations,
                route_indices,
            )
        )

        return {
            "route": route_result[
                "route"
            ],
            "route_indices": route_indices,
            "total_distance_km": route_result[
                "total_distance_km"
            ],
            "total_travel_time_minutes": route_result[
                "total_travel_time_minutes"
            ],
            "segments": route_result[
                "segments"
            ],
            "beam_width": self.beam_width,
        }

    # ==================================================================
    # VALIDATION
    # ==================================================================

    @staticmethod
    def _validate_indices(
        locations: List[Dict[str, Any]],
        start_index: int,
        end_index: Optional[int],
    ) -> None:

        count = len(
            locations
        )

        if (
            start_index < 0
            or start_index >= count
        ):
            raise IndexError(
                f"start_index {start_index} "
                f"is outside the available "
                f"locations."
            )

        if end_index is not None:

            if (
                end_index < 0
                or end_index >= count
            ):
                raise IndexError(
                    f"end_index {end_index} "
                    f"is outside the available "
                    f"locations."
                )

            if end_index == start_index:
                raise ValueError(
                    "start_index and end_index "
                    "cannot be the same."
                )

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
    def _empty_result() -> Dict[str, Any]:

        return {
            "route": [],
            "route_indices": [],
            "total_distance_km": 0.0,
            "total_travel_time_minutes": 0.0,
            "segments": [],
            "beam_width": DEFAULT_BEAM_WIDTH,
        }


# ======================================================================
# TEST
# ======================================================================

if __name__ == "__main__":

    print("=" * 90)
    print("SMARTTRIP AI - BEAM SEARCH TEST")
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

    # --------------------------------------------------------------
    # CREATE SEARCHER
    # --------------------------------------------------------------

    searcher = BeamSearch(
        beam_width=5,
    )

    # --------------------------------------------------------------
    # RUN BEAM SEARCH
    # --------------------------------------------------------------

    result = searcher.search(
        locations,
        start_index=0,
    )

    print("\n1. INPUT LOCATIONS")
    print("-" * 90)

    for index, location in enumerate(
        locations
    ):

        print(
            f"{index}: "
            f"{location['name']}"
        )

    # --------------------------------------------------------------
    # OPTIMIZED ROUTE
    # --------------------------------------------------------------

    print("\n2. OPTIMIZED ROUTE")
    print("-" * 90)

    print(
        " -> ".join(
            result["route"]
        )
    )

    print(
        f"\nRoute indices       : "
        f"{result['route_indices']}"
    )

    print(
        f"Total distance      : "
        f"{result['total_distance_km']:.4f} km"
    )

    print(
        f"Total travel time   : "
        f"{result['total_travel_time_minutes']:.2f} minutes"
    )

    print(
        f"Beam width          : "
        f"{result['beam_width']}"
    )

    # --------------------------------------------------------------
    # SEGMENTS
    # --------------------------------------------------------------

    print("\n3. TRAVEL SEGMENTS")
    print("-" * 90)

    for segment in result[
        "segments"
    ]:

        print(
            f"{segment['from']} "
            f"-> {segment['to']} | "
            f"{segment['distance_km']:.4f} km | "
            f"{segment['travel_time_minutes']:.2f} min"
        )

    # --------------------------------------------------------------
    # FIXED ENDPOINT TEST
    # --------------------------------------------------------------

    print("\n4. FIXED ENDPOINT TEST")
    print("-" * 90)

    fixed_result = searcher.search(
        locations,
        start_index=0,
        end_index=2,
    )

    print(
        " -> ".join(
            fixed_result["route"]
        )
    )

    print(
        f"Total distance      : "
        f"{fixed_result['total_distance_km']:.4f} km"
    )

    print(
        f"Total travel time   : "
        f"{fixed_result['total_travel_time_minutes']:.2f} minutes"
    )

    # --------------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------------

    route_count = len(
        result["route_indices"]
    )

    unique_count = len(
        set(
            result["route_indices"]
        )
    )

    all_locations_used = (
        route_count
        == len(locations)
    )

    no_duplicates = (
        route_count
        == unique_count
    )

    fixed_endpoint_correct = (
        fixed_result["route_indices"][-1]
        == 2
    )

    print("\n5. VALIDATION")
    print("-" * 90)

    print(
        f"All locations used    : "
        f"{'PASS' if all_locations_used else 'FAIL'}"
    )

    print(
        f"No duplicate stops    : "
        f"{'PASS' if no_duplicates else 'FAIL'}"
    )

    print(
        f"Fixed endpoint        : "
        f"{'PASS' if fixed_endpoint_correct else 'FAIL'}"
    )

    print("\n" + "=" * 90)

    if (
        all_locations_used
        and no_duplicates
        and fixed_endpoint_correct
    ):
        print(
            "BEAM SEARCH TEST PASSED"
        )
    else:
        print(
            "BEAM SEARCH TEST FAILED"
        )

    print("=" * 90)