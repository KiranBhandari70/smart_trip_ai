from typing import Optional

from models.transportation.beam_search import (
    BeamSearch,
    TransportPath,
)


class TransportationService:
    """
    High-level transportation recommendation service.

    Data source:
        Official DoTM passenger fare dataset.

    Search engine:
        Beam Search over the validated DoTM route graph.
    """

    VALID_FARE_TYPES = {
        "old",
        "normal",
        "deluxe",
        "super_deluxe",
    }

    def __init__(
        self,
        beam_width: int = 5,
        max_legs: int = 4,
        fare_type: str = "normal",
        fare_weight: float = 0.6,
        distance_weight: float = 0.4,
    ):
        if fare_type not in self.VALID_FARE_TYPES:
            raise ValueError(
                f"Invalid fare type: {fare_type}. "
                f"Available: "
                f"{sorted(self.VALID_FARE_TYPES)}"
            )

        self.searcher = BeamSearch(
            beam_width=beam_width,
            max_legs=max_legs,
            fare_type=fare_type,
            fare_weight=fare_weight,
            distance_weight=distance_weight,
        )

        self.fare_type = fare_type

    # ------------------------------------------------------------------
    # Main recommendation
    # ------------------------------------------------------------------

    def recommend(
        self,
        origin: str,
        destination: str,
        top_k: int = 3,
    ) -> list[dict]:
        """
        Return the best transportation recommendations.

        Only routes contained in the official DoTM dataset
        can appear in the result.
        """

        if not origin or not origin.strip():
            raise ValueError(
                "Origin cannot be empty."
            )

        if not destination or not destination.strip():
            raise ValueError(
                "Destination cannot be empty."
            )

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than 0."
            )

        paths = self.searcher.search(
            origin=origin,
            destination=destination,
        )

        return [
            self._path_to_dict(path, rank)
            for rank, path in enumerate(
                paths[:top_k],
                start=1,
            )
        ]

    # ------------------------------------------------------------------
    # Best recommendation
    # ------------------------------------------------------------------

    def best(
    self,
    origin: str,
    destination: str,
    ) -> Optional[dict]:
        """
        Return the best transportation option.

        Priority:
            1. Direct official DoTM route
            2. Beam Search multi-leg route

        This ensures that an available direct route is always
        preferred over an indirect route.
        """

        # --------------------------------------------------------------
        # First: check for a direct official DoTM route
        # --------------------------------------------------------------

        direct_route = self.direct(
            origin=origin,
            destination=destination,
        )

        if direct_route is not None:
            return direct_route

        # --------------------------------------------------------------
        # Fallback: Beam Search for multi-leg route
        # --------------------------------------------------------------

        recommendations = self.recommend(
            origin=origin,
            destination=destination,
            top_k=1,
        )

        if not recommendations:
            return None

        return recommendations[0]


    # ------------------------------------------------------------------
    # Direct route
    # ------------------------------------------------------------------

    def direct(
        self,
        origin: str,
        destination: str,
    ) -> Optional[dict]:
        """
        Return the direct official DoTM route if one exists.
        """

        path = self.searcher.direct_route(
            origin=origin,
            destination=destination,
        )

        if path is None:
            return None

        return self._path_to_dict(
            path,
            rank=1,
        )

    # ------------------------------------------------------------------
    # Path conversion
    # ------------------------------------------------------------------

    def _path_to_dict(
        self,
        path: TransportPath,
        rank: int,
    ) -> dict:

        return {
            "rank": rank,
            "transport_type": "bus",
            "source_type": "dotm_official_fare",
            "fare_type": self.fare_type,
            "origin": path.locations[0],
            "destination": path.locations[-1],
            "locations": path.locations,
            "total_legs": path.total_legs,
            "total_distance_km": round(
                path.total_distance_km,
                2,
            ),
            "total_fare_npr": round(
                path.total_fare_npr,
                2,
            ),
            "score": round(
                path.score,
                6,
            ),
            "legs": [
                self._leg_to_dict(leg)
                for leg in path.legs
            ],
        }

    # ------------------------------------------------------------------
    # Leg conversion
    # ------------------------------------------------------------------

    @staticmethod
    def _leg_to_dict(leg) -> dict:

        return {
            "dotm_route_id": leg.dotm_route_id,
            "origin": leg.origin,
            "destination": leg.destination,
            "route": leg.route,
            "distance_km": round(
                leg.distance_km,
                2,
            ),
            "fare_npr": round(
                leg.fare_npr,
                2,
            ),
            "fare_type": leg.fare_type,
        }


# ----------------------------------------------------------------------
# Manual test
# ----------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 80)
    print("SMARTTRIP AI - TRANSPORTATION SERVICE")
    print("=" * 80)

    service = TransportationService(
        beam_width=5,
        max_legs=3,
        fare_type="normal",
    )

    # --------------------------------------------------------------
    # Direct route
    # --------------------------------------------------------------

    print("\nDIRECT ROUTE")
    print("-" * 80)

    direct = service.direct(
        "Kakadbhitta",
        "Pokhara",
    )

    if direct:

        print(
            f"Route       : "
            f"{direct['origin']} -> "
            f"{direct['destination']}"
        )

        print(
            f"Distance    : "
            f"{direct['total_distance_km']} km"
        )

        print(
            f"Fare        : "
            f"NPR {direct['total_fare_npr']}"
        )

        print(
            f"Fare type   : "
            f"{direct['fare_type']}"
        )

    else:

        print(
            "No direct official DoTM route."
        )

    # --------------------------------------------------------------
    # Recommendations
    # --------------------------------------------------------------

    print("\nRECOMMENDATIONS")
    print("-" * 80)

    recommendations = service.recommend(
        origin="Kakadbhitta",
        destination="Pokhara",
        top_k=3,
    )

    if not recommendations:

        print(
            "No transportation path found "
            "in the official DoTM dataset."
        )

    else:

        for recommendation in recommendations:

            print(
                f"\nRecommendation "
                f"#{recommendation['rank']}"
            )

            print(
                f"  Locations : "
                f"{' -> '.join(recommendation['locations'])}"
            )

            print(
                f"  Legs      : "
                f"{recommendation['total_legs']}"
            )

            print(
                f"  Distance  : "
                f"{recommendation['total_distance_km']} km"
            )

            print(
                f"  Fare      : "
                f"NPR {recommendation['total_fare_npr']}"
            )

            print(
                f"  Score     : "
                f"{recommendation['score']}"
            )

            for leg in recommendation["legs"]:

                print(
                    f"    "
                    f"{leg['origin']} -> "
                    f"{leg['destination']} | "
                    f"{leg['distance_km']} km | "
                    f"NPR {leg['fare_npr']}"
                )

    print("\n" + "=" * 80)
    print("TRANSPORTATION SERVICE TEST COMPLETE")
    print("=" * 80)