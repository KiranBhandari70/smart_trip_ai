from dataclasses import dataclass
from typing import List, Optional

from models.transportation.route_matrix import RouteMatrix


@dataclass
class TransportLeg:
    """One official DoTM route used in a journey."""

    origin: str
    destination: str
    route: str
    distance_km: float
    fare_npr: float
    fare_type: str
    dotm_route_id: int


@dataclass
class TransportPath:
    """Complete transportation path."""

    locations: List[str]
    legs: List[TransportLeg]
    total_distance_km: float
    total_fare_npr: float
    total_legs: int
    score: float


class BeamSearch:
    """
    Beam Search over the official DoTM transportation graph.

    Only routes present in transport.csv are considered.

    The search can optimize for:
        - fare
        - distance
        - balanced fare + distance
    """

    VALID_FARE_TYPES = {
        "old": "old_fare_npr",
        "normal": "normal_fare_npr",
        "deluxe": "deluxe_fare_npr",
        "super_deluxe": "super_deluxe_fare_npr",
    }

    def __init__(
        self,
        route_matrix: Optional[RouteMatrix] = None,
        beam_width: int = 5,
        max_legs: int = 4,
        fare_type: str = "normal",
        fare_weight: float = 0.6,
        distance_weight: float = 0.4,
    ):
        if beam_width <= 0:
            raise ValueError(
                "beam_width must be greater than 0."
            )

        if max_legs <= 0:
            raise ValueError(
                "max_legs must be greater than 0."
            )

        if fare_type not in self.VALID_FARE_TYPES:
            raise ValueError(
                f"Unsupported fare type: {fare_type}. "
                f"Choose from: "
                f"{list(self.VALID_FARE_TYPES.keys())}"
            )

        if fare_weight < 0 or distance_weight < 0:
            raise ValueError(
                "Weights cannot be negative."
            )

        if fare_weight + distance_weight == 0:
            raise ValueError(
                "At least one search weight must be greater than 0."
            )

        self.route_matrix = (
            route_matrix
            if route_matrix is not None
            else RouteMatrix()
        )

        self.beam_width = beam_width
        self.max_legs = max_legs
        self.fare_type = fare_type

        total_weight = fare_weight + distance_weight

        self.fare_weight = (
            fare_weight / total_weight
        )

        self.distance_weight = (
            distance_weight / total_weight
        )

    # ------------------------------------------------------------------
    # Public search
    # ------------------------------------------------------------------

    def search(
    self,
    origin: str,
    destination: str,
    ) -> List[TransportPath]:
        """
        Find transportation paths from origin to destination.

        Destination-reaching paths are collected before beam
        pruning so that a valid route is never discarded merely
        because it is outside the current beam width.
        """

        origin = origin.strip()
        destination = destination.strip()

        if not origin or not destination:
            raise ValueError(
                "Origin and destination cannot be empty."
            )

        if self._normalize(origin) == self._normalize(
            destination
        ):
            return []

        origin_name = self._resolve_location(origin)

        destination_name = self._resolve_location(
            destination
        )

        if origin_name is None:
            return []

        if destination_name is None:
            return []

        beam = [
            {
                "locations": [origin_name],
                "legs": [],
                "distance": 0.0,
                "fare": 0.0,
                "score": 0.0,
            }
        ]

        completed_paths = []

        for _ in range(self.max_legs):

            candidates = []

            for state in beam:

                current_location = (
                    state["locations"][-1]
                )

                routes = (
                    self.route_matrix.get_routes_from(
                        current_location
                    )
                )

                for _, route in routes.iterrows():

                    next_location = str(
                        route["destination"]
                    )

                    # Prevent cycles.
                    if self._location_in_path(
                        next_location,
                        state["locations"],
                    ):
                        continue

                    fare = self._get_fare(route)

                    distance = float(
                        route["distance_km"]
                    )

                    leg = TransportLeg(
                        origin=str(
                            route["origin"]
                        ),
                        destination=next_location,
                        route=str(
                            route["route"]
                        ),
                        distance_km=distance,
                        fare_npr=fare,
                        fare_type=self.fare_type,
                        dotm_route_id=int(
                            route["dotm_route_id"]
                        ),
                    )

                    new_state = {
                        "locations": (
                            state["locations"]
                            + [next_location]
                        ),
                        "legs": (
                            state["legs"]
                            + [leg]
                        ),
                        "distance": (
                            state["distance"]
                            + distance
                        ),
                        "fare": (
                            state["fare"]
                            + fare
                        ),
                        "score": 0.0,
                    }

                    candidates.append(
                        new_state
                    )

            if not candidates:
                break

            # ----------------------------------------------------------
            # Score all candidates
            # ----------------------------------------------------------

            self._calculate_scores(
                candidates
            )

            # ----------------------------------------------------------
            # IMPORTANT:
            # Collect destination paths BEFORE beam pruning.
            # ----------------------------------------------------------

            remaining_candidates = []

            for candidate in candidates:

                if (
                    self._normalize(
                        candidate["locations"][-1]
                    )
                    == self._normalize(
                        destination_name
                    )
                ):

                    completed_paths.append(
                        self._create_path(
                            candidate
                        )
                    )

                else:

                    remaining_candidates.append(
                        candidate
                    )

            # ----------------------------------------------------------
            # Beam pruning applies only to paths that have NOT
            # reached the destination.
            # ----------------------------------------------------------

            remaining_candidates.sort(
                key=lambda state: state["score"]
            )

            beam = remaining_candidates[
                : self.beam_width
            ]

            if not beam:
                break

        return self._rank_paths(
            completed_paths
        )
        # ------------------------------------------------------------------
    # Direct route
    # ------------------------------------------------------------------

    def direct_route(
        self,
        origin: str,
        destination: str,
    ) -> Optional[TransportPath]:
        """
        Return the direct DoTM route if available.
        """

        route = self.route_matrix.get_route(
            origin,
            destination,
        )
        reversed_route = False

        if route is None:
            route = self.route_matrix.get_reverse_route(
                origin,
                destination,
            )
            reversed_route = route is not None

        if route is None:
            return None

        fare = self._get_fare(route)
        leg_origin = str(route["destination"] if reversed_route else route["origin"])
        leg_destination = str(route["origin"] if reversed_route else route["destination"])
        raw_route_label = str(route["route"])
        if reversed_route and "-" in raw_route_label:
            parts = [part.strip() for part in raw_route_label.split("-") if part.strip()]
            leg_route = "-".join(reversed(parts)) if len(parts) >= 2 else f"{leg_origin}-{leg_destination}"
        else:
            leg_route = raw_route_label

        leg = TransportLeg(
            origin=leg_origin,
            destination=leg_destination,
            route=leg_route,
            distance_km=float(
                route["distance_km"]
            ),
            fare_npr=fare,
            fare_type=self.fare_type,
            dotm_route_id=int(
                route["dotm_route_id"]
            ),
        )

        return TransportPath(
            locations=[
                leg_origin,
                leg_destination,
            ],
            legs=[leg],
            total_distance_km=leg.distance_km,
            total_fare_npr=leg.fare_npr,
            total_legs=1,
            score=self._calculate_path_score(
                leg.distance_km,
                leg.fare_npr,
            ),
        )

    # ------------------------------------------------------------------
    # Fare
    # ------------------------------------------------------------------

    def _get_fare(self, route) -> float:

        fare_column = self.VALID_FARE_TYPES[
            self.fare_type
        ]

        fare = route[fare_column]

        if fare is None:
            raise ValueError(
                f"Missing {self.fare_type} fare "
                f"for DoTM route "
                f"{route['dotm_route_id']}."
            )

        return float(fare)

    # ------------------------------------------------------------------
    # Score calculation
    # ------------------------------------------------------------------

    def _calculate_scores(
        self,
        candidates,
    ):

        if not candidates:
            return

        max_fare = max(
            candidate["fare"]
            for candidate in candidates
        )

        max_distance = max(
            candidate["distance"]
            for candidate in candidates
        )

        for candidate in candidates:

            if max_fare > 0:
                fare_score = (
                    candidate["fare"]
                    / max_fare
                )
            else:
                fare_score = 0.0

            if max_distance > 0:
                distance_score = (
                    candidate["distance"]
                    / max_distance
                )
            else:
                distance_score = 0.0

            candidate["score"] = (
                self.fare_weight * fare_score
                + self.distance_weight
                * distance_score
            )

    def _calculate_path_score(
        self,
        distance: float,
        fare: float,
    ) -> float:

        # For a standalone path, use the weighted
        # absolute values. Search candidates are
        # normalized against their current beam.
        return (
            self.fare_weight * fare
            + self.distance_weight * distance
        )

    # ------------------------------------------------------------------
    # Path creation
    # ------------------------------------------------------------------

    def _create_path(
        self,
        state,
    ) -> TransportPath:

        return TransportPath(
            locations=list(
                state["locations"]
            ),
            legs=list(
                state["legs"]
            ),
            total_distance_km=float(
                state["distance"]
            ),
            total_fare_npr=float(
                state["fare"]
            ),
            total_legs=len(
                state["legs"]
            ),
            score=float(
                state["score"]
            ),
        )

    # ------------------------------------------------------------------
    # Ranking
    # ------------------------------------------------------------------

    @staticmethod
    def _rank_paths(
        paths: List[TransportPath],
    ) -> List[TransportPath]:

        # Remove duplicate paths.
        unique = {}

        for path in paths:

            key = tuple(
                path.locations
            )

            if key not in unique:
                unique[key] = path

        result = list(
            unique.values()
        )

        result.sort(
            key=lambda path: (
                path.score,
                path.total_fare_npr,
                path.total_distance_km,
                path.total_legs,
            )
        )

        return result

    # ------------------------------------------------------------------
    # Location helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize(
        location: str,
    ) -> str:

        return (
            " ".join(
                str(location)
                .strip()
                .lower()
                .split()
            )
        )

    def _resolve_location(
        self,
        location: str,
    ) -> Optional[str]:

        normalized = self._normalize(
            location
        )

        for available in (
            self.route_matrix.get_origins()
            + self.route_matrix.get_all_destinations()
        ):

            if (
                self._normalize(available)
                == normalized
            ):
                return available

        return None

    def _location_in_path(
        self,
        location: str,
        locations: List[str],
    ) -> bool:

        normalized = self._normalize(
            location
        )

        return any(
            self._normalize(existing)
            == normalized
            for existing in locations
        )


# ----------------------------------------------------------------------
# Manual test
# ----------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 80)
    print("SMARTTRIP AI - TRANSPORT BEAM SEARCH")
    print("=" * 80)

    searcher = BeamSearch(
        beam_width=5,
        max_legs=3,
        fare_type="normal",
        fare_weight=0.6,
        distance_weight=0.4,
    )

    # --------------------------------------------------------------
    # Direct route
    # --------------------------------------------------------------

    print("\nDIRECT ROUTE")
    print("-" * 80)

    direct = searcher.direct_route(
        "Kakadbhitta",
        "Pokhara",
    )

    if direct:

        print(
            f"Locations : "
            f"{' -> '.join(direct.locations)}"
        )

        print(
            f"Distance  : "
            f"{direct.total_distance_km:.2f} km"
        )

        print(
            f"Fare      : "
            f"NPR {direct.total_fare_npr:.2f}"
        )

    else:
        print("No direct DoTM route found.")

    # --------------------------------------------------------------
    # Beam Search
    # --------------------------------------------------------------

    print("\nBEAM SEARCH")
    print("-" * 80)

    paths = searcher.search(
        "Kakadbhitta",
        "Pokhara",
    )

    if not paths:

        print(
            "No transportation path found "
            "in the official DoTM dataset."
        )

    else:

        for index, path in enumerate(
            paths[:5],
            start=1,
        ):

            print(
                f"\nPath {index}"
            )

            print(
                f"  Locations : "
                f"{' -> '.join(path.locations)}"
            )

            print(
                f"  Legs      : "
                f"{path.total_legs}"
            )

            print(
                f"  Distance  : "
                f"{path.total_distance_km:.2f} km"
            )

            print(
                f"  Fare      : "
                f"NPR {path.total_fare_npr:.2f}"
            )

            print(
                f"  Score     : "
                f"{path.score:.6f}"
            )

            for leg in path.legs:

                print(
                    f"    "
                    f"{leg.origin} -> "
                    f"{leg.destination} | "
                    f"{leg.distance_km:.2f} km | "
                    f"NPR {leg.fare_npr:.2f}"
                )

    print("\n" + "=" * 80)
    print("BEAM SEARCH TEST COMPLETE")
    print("=" * 80)