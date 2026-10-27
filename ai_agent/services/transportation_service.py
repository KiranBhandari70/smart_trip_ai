import heapq
import math
import statistics
from pathlib import Path
from typing import Optional

import pandas as pd

from models.transportation.beam_search import (
    BeamSearch,
    TransportLeg,
    TransportPath,
)
from config import settings
from integrations.maps.google_routes import GoogleRoutesClient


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
        routes_client=None,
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
        self.routes_client = routes_client or GoogleRoutesClient(api_key=settings.google_routes_api_key)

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
    origin_latitude: Optional[float] = None,
    origin_longitude: Optional[float] = None,
    destination_latitude: Optional[float] = None,
    destination_longitude: Optional[float] = None,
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
            dataset_path = self._find_dataset_path(origin, destination)
            if dataset_path is not None:
                return dataset_path
            live_route = self._google_transit_route(
                origin,
                destination,
                origin_latitude,
                origin_longitude,
                destination_latitude,
                destination_longitude,
            )
            if live_route is not None:
                return live_route
            return {
                "rank": 1,
                "transport_type": "public transit",
                "source_type": "fare_unavailable",
                "estimated": False,
                "fare_available": False,
                "fare_type": self.fare_type,
                "origin": origin,
                "destination": destination,
                "locations": [origin, destination],
                "total_legs": 0,
                "total_distance_km": None,
                "total_fare_npr": None,
                "score": None,
                "legs": [],
                "message": "No official route fare or live transit fare was available for this origin and destination.",
            }

        return recommendations[0]

    def _google_transit_route(self, origin, destination, origin_latitude, origin_longitude,
                              destination_latitude, destination_longitude):
        if not getattr(self.routes_client, "configured", False):
            return None
        origin_location = (
            {"latitude": float(origin_latitude), "longitude": float(origin_longitude)}
            if origin_latitude is not None and origin_longitude is not None
            else {"address": f"{origin}, Nepal"}
        )
        destination_location = (
            {"latitude": float(destination_latitude), "longitude": float(destination_longitude)}
            if destination_latitude is not None and destination_longitude is not None
            else {"address": f"{destination}, Nepal"}
        )
        result = self.routes_client.compute_route(origin_location, destination_location, travel_mode="TRANSIT")
        routes = result.get("routes") if result.get("available") else None
        if not routes:
            return None
        route = routes[0]
        fare = (route.get("travelAdvisory") or {}).get("transitFare") or {}
        currency = str(fare.get("currencyCode") or "").upper()
        try:
            amount = float(fare.get("units") or 0) + float(fare.get("nanos") or 0) / 1_000_000_000
        except (TypeError, ValueError):
            amount = 0.0
        fare_available = bool(fare) and bool(currency) and amount >= 0
        distance_meters = route.get("distanceMeters")
        try:
            distance_km = round(float(distance_meters) / 1000, 2) if distance_meters is not None else None
        except (TypeError, ValueError):
            distance_km = None
        result_value = {
            "rank": 1,
            "transport_type": "transit",
            "source_type": "google_routes_api",
            "estimated": True,
            "fare_available": fare_available,
            "fare_type": "transit",
            "origin": origin,
            "destination": destination,
            "locations": [origin, destination],
            "total_legs": len((route.get("legs") or [{}])[0].get("steps") or []),
            "total_distance_km": distance_km,
            "duration": route.get("duration"),
            "total_fare_npr": round(amount, 2) if fare_available and currency == "NPR" else None,
            "fare_amount": round(amount, 2) if fare_available else None,
            "fare_currency": currency if fare_available else None,
            "score": None,
            "legs": [],
            "message": "Fare returned by Google Transit; confirm before booking." if fare_available else "Google found a transit route but did not return fare data.",
        }
        return result_value

    @staticmethod
    def _normalize_location(value: str) -> str:
        normalized = " ".join(str(value or "").strip().lower().split())
        for suffix in (", nepal", " nepal"):
            if normalized.endswith(suffix):
                normalized = normalized[:-len(suffix)].strip()
        return normalized

    def _find_dataset_path(self, origin: str, destination: str) -> Optional[dict]:
        """Find a fare-minimizing path over all official data rows, without beam/leg limits."""
        matrix = self.searcher.route_matrix
        data = matrix.data
        start_key = self._normalize_location(origin)
        target_key = self._normalize_location(destination)
        names = {}
        adjacency = {}
        fare_column = self.searcher.VALID_FARE_TYPES[self.fare_type]
        for _, row in data.iterrows():
            source_name = str(row.get("origin", "")).strip()
            target_name = str(row.get("destination", "")).strip()
            source_key = self._normalize_location(source_name)
            next_key = self._normalize_location(target_name)
            if source_key and next_key:
                names[source_key] = source_name
                names[next_key] = target_name
                adjacency.setdefault(source_key, []).append(row)

        def resolve_node(query_key: str) -> Optional[str]:
            if query_key in names:
                return query_key
            matches = [
                key for key in names
                if key and (key in query_key or query_key in key)
            ]
            return max(matches, key=len) if matches else None

        resolved_start = resolve_node(start_key)
        resolved_target = resolve_node(target_key)
        starts = [resolved_start] if resolved_start else []
        targets = {resolved_target} if resolved_target else set()
        if not starts or not targets or starts[0] in targets:
            return None

        start_key = starts[0]
        queue = [(0.0, 0.0, start_key, [])]
        best = {start_key: 0.0}
        while queue:
            fare_so_far, distance_so_far, node, legs = heapq.heappop(queue)
            if fare_so_far > best.get(node, math.inf):
                continue
            if node in targets:
                locations = [legs[0].origin] + [leg.destination for leg in legs]
                path = TransportPath(
                    locations=locations,
                    legs=legs,
                    total_distance_km=distance_so_far,
                    total_fare_npr=fare_so_far,
                    total_legs=len(legs),
                    score=self.searcher._calculate_path_score(distance_so_far, fare_so_far),
                )
                return self._path_to_dict(path, rank=1)
            for row in adjacency.get(node, []):
                next_name = str(row.get("destination", "")).strip()
                next_key = self._normalize_location(next_name)
                if any(self._normalize_location(leg.origin) == next_key for leg in legs):
                    continue
                fare = float(row.get(fare_column) or 0.0)
                distance = float(row.get("distance_km") or 0.0)
                if not math.isfinite(fare) or fare <= 0 or not math.isfinite(distance) or distance <= 0:
                    continue
                next_fare = fare_so_far + fare
                if next_fare >= best.get(next_key, math.inf):
                    continue
                best[next_key] = next_fare
                legs_next = legs + [TransportLeg(
                    origin=str(row.get("origin", "")),
                    destination=next_name,
                    route=str(row.get("route", "")),
                    distance_km=distance,
                    fare_npr=fare,
                    fare_type=self.fare_type,
                    dotm_route_id=int(row.get("dotm_route_id") or 0),
                )]
                heapq.heappush(queue, (next_fare, distance_so_far + distance, next_key, legs_next))
        return None

    def _estimate_from_dataset(
        self,
        origin: str,
        destination: str,
        origin_latitude: Optional[float],
        origin_longitude: Optional[float],
        destination_latitude: Optional[float],
        destination_longitude: Optional[float],
    ) -> Optional[dict]:
        origin_coordinates = self._dataset_coordinates(origin)
        destination_coordinates = self._dataset_coordinates(destination)
        if origin_latitude is None or origin_longitude is None:
            if origin_coordinates:
                origin_latitude, origin_longitude = origin_coordinates
        if destination_latitude is None or destination_longitude is None:
            if destination_coordinates:
                destination_latitude, destination_longitude = destination_coordinates

        coordinates = (origin_latitude, origin_longitude, destination_latitude, destination_longitude)
        try:
            if any(value is None or not math.isfinite(float(value)) for value in coordinates):
                return None
            lat1, lon1, lat2, lon2 = map(float, coordinates)
        except (TypeError, ValueError):
            return None
        radius_km = 6371.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        d_phi, d_lambda = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
        haversine = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
        straight_distance = 2 * radius_km * math.asin(min(1.0, math.sqrt(haversine)))
        if straight_distance <= 1:
            return None

        fare_column = self.searcher.VALID_FARE_TYPES[self.fare_type]
        data = self.searcher.route_matrix.data
        rates = []
        for _, row in data.iterrows():
            distance = float(row.get("distance_km") or 0.0)
            fare = float(row.get(fare_column) or 0.0)
            if distance > 0 and fare > 0 and math.isfinite(distance) and math.isfinite(fare):
                rates.append(fare / distance)
        if not rates:
            return None

        road_distance = straight_distance * 1.3
        rate_per_km = statistics.median(rates)
        estimated_fare = round(road_distance * rate_per_km, 2)
        sorted_rates = sorted(rates)
        low_rate = sorted_rates[int((len(sorted_rates) - 1) * 0.25)]
        high_rate = sorted_rates[int((len(sorted_rates) - 1) * 0.75)]
        return {
            "rank": 1,
            "transport_type": "estimated_bus",
            "source_type": "dataset_based_estimate",
            "estimated": True,
            "estimate_method": "Approximate road distance (1.3× geodesic distance using trained destination/district coordinates) × median per-km fare from the DoTM dataset.",
            "coordinate_source": "smarttrip_trained_destination_dataset",
            "fare_type": self.fare_type,
            "origin": origin,
            "destination": destination,
            "locations": [origin, destination],
            "total_legs": 1,
            "total_distance_km": round(road_distance, 2),
            "total_fare_npr": estimated_fare,
            "estimated_fare_range_npr": [
                round(road_distance * low_rate, 2),
                round(road_distance * high_rate, 2),
            ],
            "score": None,
            "legs": [{
                "dotm_route_id": None,
                "origin": origin,
                "destination": destination,
                "route": "Estimated route; verify locally before travel.",
                "distance_km": round(road_distance, 2),
                "fare_npr": estimated_fare,
                "fare_type": self.fare_type,
                "estimated": True,
            }],
        }

    @staticmethod
    def _dataset_coordinates(place: str) -> Optional[tuple[float, float]]:
        """Resolve coordinates from the local trained destination/district tables."""
        data_dir = Path(__file__).resolve().parents[1] / "data" / "processed"
        destinations_path = data_dir / "destinations.csv"
        districts_path = data_dir / "districts.csv"
        query = TransportationService._normalize_location(place)
        if not query:
            return None

        def coordinates(row):
            try:
                latitude = float(row.get("latitude"))
                longitude = float(row.get("longitude"))
                if math.isfinite(latitude) and math.isfinite(longitude):
                    return latitude, longitude
            except (TypeError, ValueError):
                pass
            return None

        if districts_path.exists():
            districts = pd.read_csv(districts_path)
            matches = districts[
                districts["district_name"].astype(str).map(TransportationService._normalize_location) == query
            ]
            if not matches.empty:
                return coordinates(matches.iloc[0])

        if destinations_path.exists():
            destinations = pd.read_csv(destinations_path)
            normalized_names = destinations["destination_name"].astype(str).map(
                TransportationService._normalize_location
            )
            exact = destinations[normalized_names == query]
            if not exact.empty:
                return coordinates(exact.iloc[0])
            contained = destinations[
                normalized_names.map(lambda name: bool(name) and (query in name or name in query))
            ].copy()
            if not contained.empty:
                contained["_name_length"] = normalized_names.loc[contained.index].str.len()
                return coordinates(contained.sort_values("_name_length", ascending=False).iloc[0])
        return None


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
            "fare_available": True,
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
