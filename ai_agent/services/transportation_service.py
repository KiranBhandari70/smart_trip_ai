"""
SmartTrip AI - Transportation Service

Integrates:

    Itinerary / Itinerary GA
            ↓
    TransportationService
            ↓
    RouteMatrix
            ↓
    BeamSearch
            ↓
    Optimized transportation details

The service does NOT modify the existing itinerary optimizer.
It enriches the itinerary with transportation information.
"""

from __future__ import annotations

import copy
import os
import sys
from typing import Any, Dict, List, Optional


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
    )
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(
        0,
        PROJECT_ROOT,
    )


from models.transportation.beam_search import (
    BeamSearch,
)

from models.transportation.route_matrix import (
    RouteMatrix,
)


# ======================================================================
# DEFAULTS
# ======================================================================

DEFAULT_AVERAGE_SPEED_KMH = 25.0
DEFAULT_BEAM_WIDTH = 5

DEFAULT_TRANSPORT_MODE = "road"

# Estimated road transport cost.
# This is deliberately configurable because actual Nepal
# transport pricing varies by vehicle, route and provider.
DEFAULT_COST_PER_KM_NPR = 40.0


class TransportationService:
    """
    Transportation orchestration service.

    Responsibilities:

    1. Extract locations from itinerary days.
    2. Build route matrix.
    3. Optimize visit order using Beam Search.
    4. Calculate distance and travel time.
    5. Estimate transportation cost.
    6. Attach transportation data to the itinerary.
    """

    def __init__(
        self,
        average_speed_kmh: float = DEFAULT_AVERAGE_SPEED_KMH,
        beam_width: int = DEFAULT_BEAM_WIDTH,
        cost_per_km_npr: float = DEFAULT_COST_PER_KM_NPR,
        route_matrix: Optional[RouteMatrix] = None,
        beam_search: Optional[BeamSearch] = None,
    ) -> None:

        if average_speed_kmh <= 0:
            raise ValueError(
                "average_speed_kmh must be greater than 0."
            )

        if cost_per_km_npr < 0:
            raise ValueError(
                "cost_per_km_npr cannot be negative."
            )

        self.average_speed_kmh = float(
            average_speed_kmh
        )

        self.beam_width = int(
            beam_width
        )

        self.cost_per_km_npr = float(
            cost_per_km_npr
        )

        self.route_matrix = (
            route_matrix
            if route_matrix is not None
            else RouteMatrix(
                average_speed_kmh=self.average_speed_kmh
            )
        )

        self.beam_search = (
            beam_search
            if beam_search is not None
            else BeamSearch(
                beam_width=self.beam_width,
                route_matrix=self.route_matrix,
            )
        )

    # ==================================================================
    # MAIN ENTRY POINT
    # ==================================================================

    def optimize_itinerary(
        self,
        itinerary: Dict[str, Any],
        start_location: Optional[Dict[str, Any]] = None,
        transport_mode: str = DEFAULT_TRANSPORT_MODE,
    ) -> Dict[str, Any]:
        """
        Enrich an itinerary with transportation information.

        Parameters
        ----------
        itinerary:
            Existing itinerary returned by the optimization pipeline.

        start_location:
            Optional starting location for each day.

            Example:

                {
                    "name": "Hotel",
                    "latitude": 27.7172,
                    "longitude": 85.3240
                }

        transport_mode:
            Transportation mode label.

        Returns
        -------
        Copy of itinerary with:

            transportation
                ├── days
                ├── total_distance_km
                ├── total_travel_time_minutes
                └── total_estimated_cost_npr
        """

        if not isinstance(
            itinerary,
            dict,
        ):
            raise TypeError(
                "itinerary must be a dictionary."
            )

        result = copy.deepcopy(
            itinerary
        )

        days = self._extract_days(
            result
        )

        if not days:
            result[
                "transportation"
            ] = self._empty_transportation_result()

            return result

        transportation_days = []

        total_distance = 0.0
        total_time = 0.0
        total_cost = 0.0

        for day_index, day in enumerate(
            days,
            start=1,
        ):

            day_result = self.optimize_day(
                day=day,
                day_number=day_index,
                start_location=start_location,
                transport_mode=transport_mode,
            )

            transportation_days.append(
                day_result
            )

            total_distance += (
                day_result[
                    "total_distance_km"
                ]
            )

            total_time += (
                day_result[
                    "total_travel_time_minutes"
                ]
            )

            total_cost += (
                day_result[
                    "total_estimated_cost_npr"
                ]
            )

        result[
            "transportation"
        ] = {
            "days": transportation_days,
            "total_distance_km": round(
                total_distance,
                4,
            ),
            "total_travel_time_minutes": round(
                total_time,
                2,
            ),
            "total_estimated_cost_npr": round(
                total_cost,
                2,
            ),
            "transport_mode": transport_mode,
            "average_speed_kmh": self.average_speed_kmh,
            "cost_per_km_npr": self.cost_per_km_npr,
        }

        return result

    # ==================================================================
    # DAY OPTIMIZATION
    # ==================================================================

    def optimize_day(
        self,
        day: Dict[str, Any],
        day_number: int,
        start_location: Optional[Dict[str, Any]] = None,
        transport_mode: str = DEFAULT_TRANSPORT_MODE,
    ) -> Dict[str, Any]:
        """
        Optimize transportation for one itinerary day.
        """

        if not isinstance(
            day,
            dict,
        ):
            raise TypeError(
                f"Day {day_number} must "
                f"be a dictionary."
            )

        items = self._extract_day_items(
            day
        )
        print("\n[TRANSPORT DEBUG]")
        print("Day:", day.get("day", "UNKNOWN"))
        print("Day keys:", list(day.keys()))
        print("Extracted items:", len(items))

        for i, item in enumerate(items, 1):
            print(f"  Item {i}:")
            print(f"    keys = {list(item.keys())}")
            print(f"    name = {item.get('name') or item.get('attraction_name')}")
            print(f"    latitude = {item.get('latitude')}")
            print(f"    longitude = {item.get('longitude')}")

        locations = []

        for item in items:

            location = self._extract_location(
                item
            )
            print("    extracted location =", location)

            if location is not None:
                locations.append(
                    location
                )

        # --------------------------------------------------------------
        # Optional starting point.
        #
        # We do not insert it into the attraction
        # route itself. Instead it is treated as the
        # first transportation point.
        # --------------------------------------------------------------

        route_locations = list(
            locations
        )

        has_start_location = (
            start_location is not None
        )

        if (
            has_start_location
            and self._valid_location(
                start_location
            )
        ):
            route_locations.insert(
                0,
                self._normalise_location(
                    start_location,
                    fallback_name="Start",
                ),
            )

        # --------------------------------------------------------------
        # No usable coordinates.
        # --------------------------------------------------------------

        if len(route_locations) < 2:

            return {
                "day": day_number,
                "route": [
                    self._location_name(
                        location
                    )
                    for location in route_locations
                ],
                "route_indices": list(
                    range(
                        len(route_locations)
                    )
                ),
                "segments": [],
                "total_distance_km": 0.0,
                "total_travel_time_minutes": 0.0,
                "total_estimated_cost_npr": 0.0,
                "transport_mode": transport_mode,
                "status": (
                    "insufficient_locations"
                ),
            }

        # --------------------------------------------------------------
        # Optimize route.
        # --------------------------------------------------------------

        search_result = (
            self.beam_search.search(
                route_locations,
                start_index=0,
            )
        )

        # --------------------------------------------------------------
        # Convert route segments into the
        # public transportation schema.
        # --------------------------------------------------------------

        transportation_segments = []

        for segment in search_result[
            "segments"
        ]:

            distance_km = float(
                segment[
                    "distance_km"
                ]
            )

            estimated_cost = (
                distance_km
                * self.cost_per_km_npr
            )

            transportation_segments.append(
                {
                    "from": segment[
                        "from"
                    ],
                    "to": segment[
                        "to"
                    ],
                    "distance_km": round(
                        distance_km,
                        4,
                    ),
                    "travel_time_minutes": round(
                        float(
                            segment[
                                "travel_time_minutes"
                            ]
                        ),
                        2,
                    ),
                    "transport_mode": (
                        transport_mode
                    ),
                    "estimated_cost_npr": round(
                        estimated_cost,
                        2,
                    ),
                }
            )

        total_distance = float(
            search_result[
                "total_distance_km"
            ]
        )

        total_time = float(
            search_result[
                "total_travel_time_minutes"
            ]
        )

        total_cost = (
            total_distance
            * self.cost_per_km_npr
        )

        return {
            "day": day_number,
            "route": search_result[
                "route"
            ],
            "route_indices": search_result[
                "route_indices"
            ],
            "segments": transportation_segments,
            "total_distance_km": round(
                total_distance,
                4,
            ),
            "total_travel_time_minutes": round(
                total_time,
                2,
            ),
            "total_estimated_cost_npr": round(
                total_cost,
                2,
            ),
            "transport_mode": transport_mode,
            "status": "optimized",
        }

    # ==================================================================
    # ITINERARY EXTRACTION
    # ==================================================================

    @staticmethod
    def _extract_days(
        itinerary: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """
        Supports the common itinerary structures already
        used by SmartTrip AI.
        """

        days = itinerary.get(
            "days"
        )

        if isinstance(
            days,
            list,
        ):
            return [
                day
                for day in days
                if isinstance(
                    day,
                    dict,
                )
            ]

        # Some itinerary structures may use
        # "itinerary" as the day container.
        nested = itinerary.get(
            "itinerary"
        )

        if isinstance(
            nested,
            dict,
        ):

            nested_days = nested.get(
                "days"
            )

            if isinstance(
                nested_days,
                list,
            ):
                return [
                    day
                    for day in nested_days
                    if isinstance(
                        day,
                        dict,
                    )
                ]

        if isinstance(
            nested,
            list,
        ):
            return [
                day
                for day in nested
                if isinstance(
                    day,
                    dict,
                )
            ]

        return []

    @staticmethod
    def _extract_day_items(
        day: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """
        Extract itinerary items from one day.

        Supports all itinerary naming variations used by
        SmartTrip AI, including schedule/visits.
        """

        for key in (
            "attractions",
            "schedule",
            "items",
            "activities",
            "places",
            "visits",
            "stops",
        ):
            value = day.get(key)

            if isinstance(value, list):
                return [
                    item
                    for item in value
                    if isinstance(item, dict)
                ]

        return []
    # ==================================================================
    # LOCATION EXTRACTION
    # ==================================================================

    @staticmethod
    def _extract_location(
        item: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        Extract coordinates from an itinerary item.

        Supports the field names used by the SmartTrip
        dataset and recommendation modules.
        """

        latitude = (
            item.get("latitude")
        )

        longitude = (
            item.get("longitude")
        )

        if latitude is None:
            latitude = item.get(
                "lat"
            )

        if longitude is None:
            longitude = item.get(
                "lon"
            )

        if longitude is None:
            longitude = item.get(
                "lng"
            )

        if latitude is None or longitude is None:
            return None

        try:

            latitude = float(
                latitude
            )

            longitude = float(
                longitude
            )

        except (
            TypeError,
            ValueError,
        ):

            return None

        if not (
            -90 <= latitude <= 90
        ):
            return None

        if not (
            -180 <= longitude <= 180
        ):
            return None

        return {
            "id": (
                item.get("id")
                or item.get("attraction_id")
                or item.get("destination_id")
            ),
            "name": (
                item.get("name")
                or item.get("attraction_name")
                or item.get("destination_name")
                or item.get("activity_name")
                or item.get("title")
                or "Unknown Location"
            ),
            "latitude": latitude,
            "longitude": longitude,
        }

    @staticmethod
    def _normalise_location(
        location: Dict[str, Any],
        fallback_name: str = "Location",
    ) -> Dict[str, Any]:

        return {
            "id": location.get(
                "id"
            ),
            "name": (
                location.get("name")
                or location.get("location_name")
                or fallback_name
            ),
            "latitude": float(
                location[
                    "latitude"
                ]
            ),
            "longitude": float(
                location[
                    "longitude"
                ]
            ),
        }

    @staticmethod
    def _valid_location(
        location: Dict[str, Any],
    ) -> bool:

        try:

            latitude = float(
                location[
                    "latitude"
                ]
            )

            longitude = float(
                location[
                    "longitude"
                ]
            )

        except (
            KeyError,
            TypeError,
            ValueError,
        ):

            return False

        return (
            -90 <= latitude <= 90
            and -180 <= longitude <= 180
        )

    @staticmethod
    def _location_name(
        location: Dict[str, Any],
    ) -> str:

        return str(
            location.get(
                "name",
                "Unknown Location",
            )
        )

    # ==================================================================
    # EMPTY RESULT
    # ==================================================================

    @staticmethod
    def _empty_transportation_result() -> Dict[str, Any]:

        return {
            "days": [],
            "total_distance_km": 0.0,
            "total_travel_time_minutes": 0.0,
            "total_estimated_cost_npr": 0.0,
            "transport_mode": DEFAULT_TRANSPORT_MODE,
            "average_speed_kmh": DEFAULT_AVERAGE_SPEED_KMH,
            "cost_per_km_npr": DEFAULT_COST_PER_KM_NPR,
        }


# ======================================================================
# TEST
# ======================================================================

if __name__ == "__main__":

    print("=" * 90)
    print(
        "SMARTTRIP AI - TRANSPORTATION SERVICE TEST"
    )
    print("=" * 90)

    # --------------------------------------------------------------
    # Mock itinerary shaped similarly to the
    # existing SmartTrip itinerary structure.
    # --------------------------------------------------------------

    itinerary = {
        "days": [
            {
                "day": 1,
                "attractions": [
                    {
                        "attraction_id": "A001",
                        "attraction_name": "Patan Durbar Square",
                        "latitude": 27.6729,
                        "longitude": 85.3250,
                    },
                    {
                        "attraction_id": "A002",
                        "attraction_name": "Patan Museum",
                        "latitude": 27.6740,
                        "longitude": 85.3257,
                    },
                    {
                        "attraction_id": "A003",
                        "attraction_name": "Jawalakhel Handicraft Centre",
                        "latitude": 27.6736,
                        "longitude": 85.3130,
                    },
                    {
                        "attraction_id": "A004",
                        "attraction_name": "Bungamati",
                        "latitude": 27.6308,
                        "longitude": 85.2992,
                    },
                ],
            }
        ]
    }

    service = TransportationService(
        average_speed_kmh=25.0,
        beam_width=5,
        cost_per_km_npr=40.0,
    )

    # --------------------------------------------------------------
    # RUN SERVICE
    # --------------------------------------------------------------

    result = service.optimize_itinerary(
        itinerary
    )

    transportation = result[
        "transportation"
    ]

    print("\n1. TRANSPORTATION SUMMARY")
    print("-" * 90)

    print(
        f"Total distance       : "
        f"{transportation['total_distance_km']:.4f} km"
    )

    print(
        f"Total travel time    : "
        f"{transportation['total_travel_time_minutes']:.2f} minutes"
    )

    print(
        f"Estimated cost       : "
        f"NPR "
        f"{transportation['total_estimated_cost_npr']:.2f}"
    )

    print(
        f"Transport mode       : "
        f"{transportation['transport_mode']}"
    )

    # --------------------------------------------------------------
    # DAY RESULT
    # --------------------------------------------------------------

    day_result = transportation[
        "days"
    ][0]

    print("\n2. OPTIMIZED ROUTE")
    print("-" * 90)

    print(
        " -> ".join(
            day_result[
                "route"
            ]
        )
    )

    print(
        f"\nDistance             : "
        f"{day_result['total_distance_km']:.4f} km"
    )

    print(
        f"Travel time          : "
        f"{day_result['total_travel_time_minutes']:.2f} minutes"
    )

    print(
        f"Estimated cost       : "
        f"NPR "
        f"{day_result['total_estimated_cost_npr']:.2f}"
    )

    # --------------------------------------------------------------
    # SEGMENTS
    # --------------------------------------------------------------

    print("\n3. TRANSPORT SEGMENTS")
    print("-" * 90)

    for segment in day_result[
        "segments"
    ]:

        print(
            f"{segment['from']} "
            f"-> {segment['to']} | "
            f"{segment['distance_km']:.4f} km | "
            f"{segment['travel_time_minutes']:.2f} min | "
            f"NPR {segment['estimated_cost_npr']:.2f}"
        )

    # --------------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------------

    route_count = len(
        day_result[
            "route"
        ]
    )

    segment_count = len(
        day_result[
            "segments"
        ]
    )

    all_locations_used = (
        route_count == 4
    )

    correct_segment_count = (
        segment_count == 3
    )

    has_transport_fields = all(
        all(
            key in segment
            for key in (
                "from",
                "to",
                "distance_km",
                "travel_time_minutes",
                "transport_mode",
                "estimated_cost_npr",
            )
        )
        for segment in day_result[
            "segments"
        ]
    )

    cost_matches_distance = abs(
        day_result[
            "total_estimated_cost_npr"
        ]
        - (
            day_result[
                "total_distance_km"
            ]
            * service.cost_per_km_npr
        )
    ) < 0.01

    print("\n4. VALIDATION")
    print("-" * 90)

    print(
        f"All locations used    : "
        f"{'PASS' if all_locations_used else 'FAIL'}"
    )

    print(
        f"Correct segments      : "
        f"{'PASS' if correct_segment_count else 'FAIL'}"
    )

    print(
        f"Transport fields      : "
        f"{'PASS' if has_transport_fields else 'FAIL'}"
    )

    print(
        f"Cost calculation      : "
        f"{'PASS' if cost_matches_distance else 'FAIL'}"
    )

    print("\n" + "=" * 90)

    if (
        all_locations_used
        and correct_segment_count
        and has_transport_fields
        and cost_matches_distance
    ):
        print(
            "TRANSPORTATION SERVICE TEST PASSED"
        )
    else:
        print(
            "TRANSPORTATION SERVICE TEST FAILED"
        )

    print("=" * 90)

