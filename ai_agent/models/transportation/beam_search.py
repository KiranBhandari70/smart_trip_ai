# Multi-hop bus route finder using the Beam Search algorithm for Smart Trip AI.
# Explores connecting bus legs step by step when a direct bus might not be the only option,
# keeping only the top K lowest-cost candidate paths (the "beam") at each transfer stop
# based on a weighted combination of bus fare and travel distance.

from dataclasses import dataclass
from typing import List, Optional

from models.transportation.route_matrix import RouteMatrix


# Represents a single bus segment (one hop) between two cities with its distance and fare.
@dataclass
class TransportLeg:

    origin: str
    destination: str
    route: str
    distance_km: float
    fare_npr: float
    fare_type: str
    dotm_route_id: int


# Represents a complete journey made of one or more TransportLeg hops from start to finish.
# Stores total distance, total fare in NPR, number of transfers, and cost score (lower is better).
@dataclass
class TransportPath:

    locations: List[str]
    legs: List[TransportLeg]
    total_distance_km: float
    total_fare_npr: float
    total_legs: int
    score: float


# Heuristic Beam Search engine that searches the RouteMatrix for low-cost multi-hop bus routes.
# Balances ticket fare and road distance while pruning weaker partial routes at each step.
class BeamSearch:

    # Maps user-friendly bus tier names to the matching fare column in transport.csv.
    VALID_FARE_TYPES = {
        "old": "old_fare_npr",
        "normal": "normal_fare_npr",
        "deluxe": "deluxe_fare_npr",
        "super_deluxe": "super_deluxe_fare_npr",
    }

    # Configures the Beam Search parameters and normalizes the fare and distance weights.
    # Inputs: route_matrix instance, beam_width (top states kept per hop), max_legs (max transfers),
    # fare_type (bus tier), fare_weight, and distance_weight.
    def __init__(
        self,
        route_matrix: Optional[RouteMatrix] = None,
        beam_width: int = 5,
        max_legs: int = 4,
        fare_type: str = "normal",
        fare_weight: float = 0.6,
        distance_weight: float = 0.4,
    ):
        # Validate search limits and fare tier before running any route queries.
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

        # Create a default RouteMatrix if the caller did not pass one in.
        self.route_matrix = (
            route_matrix
            if route_matrix is not None
            else RouteMatrix()
        )

        self.beam_width = beam_width
        self.max_legs = max_legs
        self.fare_type = fare_type

        # Normalize fare and distance weights so they always add up to 1.0.
        total_weight = fare_weight + distance_weight

        self.fare_weight = (
            fare_weight / total_weight
        )

        self.distance_weight = (
            distance_weight / total_weight
        )


    # Runs Beam Search to find the best direct or multi-bus paths from origin to destination.
    # Inputs: origin city name and destination city name.
    # Returns: ranked list of TransportPath objects ordered from lowest cost score to highest.
    def search(
    self,
    origin: str,
    destination: str,
    ) -> List[TransportPath]:

        origin = origin.strip()
        destination = destination.strip()

        if not origin or not destination:
            raise ValueError(
                "Origin and destination cannot be empty."
            )

        # Return no path if origin and destination are already the same place.
        if self._normalize(origin) == self._normalize(
            destination
        ):
            return []

        # Match the user's city strings against official city names in the DoTM dataset.
        origin_name = self._resolve_location(origin)

        destination_name = self._resolve_location(
            destination
        )

        if origin_name is None:
            return []

        if destination_name is None:
            return []

        # Start the beam with a single initial state positioned at the origin city.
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

        # Expand paths hop by hop up to max_legs bus segments.
        for _ in range(self.max_legs):

            candidates = []

            # Expand every partial journey currently inside the active beam.
            for state in beam:

                current_location = (
                    state["locations"][-1]
                )

                routes = (
                    self.route_matrix.get_routes_from(
                        current_location
                    )
                )

                # Try every outgoing bus route from the current stop.
                for _, route in routes.iterrows():

                    next_location = str(
                        route["destination"]
                    )

                    # Skip cities already visited in this path so we never travel in loops.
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

                    # Build a new candidate journey state with updated cumulative distance and fare.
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

            # Stop searching early if there are no outgoing routes left to explore.
            if not candidates:
                break


            # Score all expanded candidates at this depth using normalized fare and distance.
            self._calculate_scores(
                candidates
            )


            remaining_candidates = []

            # Separate candidates that reached the destination from those still in transit.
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


            # Beam pruning step: sort unfinished paths by lowest cost score and keep only beam_width best.
            remaining_candidates.sort(
                key=lambda state: state["score"]
            )

            beam = remaining_candidates[
                : self.beam_width
            ]

            if not beam:
                break

        # Deduplicate and sort all completed paths from best to worst before returning.
        return self._rank_paths(
            completed_paths
        )

    # Checks if a single non-stop bus route exists (including reverse direction fallback).
    # Inputs: origin and destination city names.
    # Returns: a single-leg TransportPath if found, or None if no direct route exists.
    def direct_route(
        self,
        origin: str,
        destination: str,
    ) -> Optional[TransportPath]:

        # First look for a forward route from origin to destination.
        route = self.route_matrix.get_route(
            origin,
            destination,
        )
        reversed_route = False

        # Fallback: if forward route is missing, check if the opposite direction route exists.
        if route is None:
            route = self.route_matrix.get_reverse_route(
                origin,
                destination,
            )
            reversed_route = route is not None

        if route is None:
            return None

        # Extract fare and flip origin/destination labels cleanly when using a reverse route.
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


    # Reads the ticket price for the selected bus tier (normal, deluxe, etc.) from a route row.
    # Input: route row or dict; Returns: ticket fare in NPR as a float.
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


    # Computes a normalized weighted cost score (between 0 and 1) for a batch of candidate states.
    # Divides each candidate's fare and distance by the batch maximum so both scales are fair.
    def _calculate_scores(
        self,
        candidates,
    ):

        if not candidates:
            return

        # Find the highest fare and distance among current candidates for min-max scaling.
        max_fare = max(
            candidate["fare"]
            for candidate in candidates
        )

        max_distance = max(
            candidate["distance"]
            for candidate in candidates
        )

        # Combine scaled fare and scaled distance using the configured weights (lower score is better).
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

    # Computes a simple weighted cost score for a single direct route path.
    # Inputs: distance in km and fare in NPR; Returns: weighted numeric score.
    def _calculate_path_score(
        self,
        distance: float,
        fare: float,
    ) -> float:

        return (
            self.fare_weight * fare
            + self.distance_weight * distance
        )


    # Converts an internal search state dictionary into a structured TransportPath dataclass.
    # Input: state dict; Returns: TransportPath instance.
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


    # Removes duplicate city sequences and sorts completed paths from best to worst.
    # Tie-breakers prefer cheaper total fare, shorter distance, and fewer bus transfers.
    @staticmethod
    def _rank_paths(
        paths: List[TransportPath],
    ) -> List[TransportPath]:

        unique = {}

        # Keep the first path seen for each unique sequence of stop locations.
        for path in paths:

            key = tuple(
                path.locations
            )

            if key not in unique:
                unique[key] = path

        result = list(
            unique.values()
        )

        # Sort ascending by weighted cost score, then fare, distance, and leg count.
        result.sort(
            key=lambda path: (
                path.score,
                path.total_fare_npr,
                path.total_distance_km,
                path.total_legs,
            )
        )

        return result


    # Lowercases and trims a city name so comparisons ignore casing and extra whitespace.
    # Input: raw location string; Returns: normalized string.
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

    # Matches user-entered city text to the exact city spelling stored in RouteMatrix.
    # Input: location string; Returns: canonical city name string or None if unknown.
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

    # Checks whether a candidate next stop has already been visited in the current path.
    # Inputs: candidate location and list of visited locations; Returns: True if already visited.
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


# Standalone terminal test block demonstrating direct lookup and multi-hop Beam Search.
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
