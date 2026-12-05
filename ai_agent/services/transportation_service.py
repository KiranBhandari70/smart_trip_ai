# Inter-city transportation routing and fare service for Smart Trip AI.
# Looks up official Nepal DoTM highway bus fares via BeamSearch and Dijkstra, with Google Transit and highway-distance fallbacks.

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


# Service class that resolves bus and transit routes, multi-leg highway paths, and NPR fares across Nepal
class TransportationService:

    # Supported DoTM bus fare tiers in the processed transportation dataset
    VALID_FARE_TYPES = {
        "old",
        "normal",
        "deluxe",
        "super_deluxe",
    }

    # Reference GPS coordinates for major Nepal transit hubs and cities
    NEPAL_HUB_COORDINATES = {
        "kathmandu": (27.7172, 85.3240),
        "ktm": (27.7172, 85.3240),
        "pokhara": (28.2096, 83.9856),
        "kaski": (28.2096, 83.9856),
        "chitwan": (27.5833, 84.5167),
        "sauraha": (27.5833, 84.5167),
        "bharatpur": (27.6833, 84.4333),
        "narayangarh": (27.7000, 84.4333),
        "narayangadh": (27.7000, 84.4333),
        "lalitpur": (27.6644, 85.3188),
        "patan": (27.6730, 85.3250),
        "bhaktapur": (27.6710, 85.4298),
        "nagarkot": (27.7170, 85.5200),
        "mustang": (28.7806, 83.7225),
        "jomsom": (28.7806, 83.7225),
        "muktinath": (28.8174, 83.8702),
        "lo manthang": (29.1829, 83.9569),
        "ilam": (26.9094, 87.9282),
        "kanyam": (26.8686, 88.0672),
        "sandakpur": (27.1058, 88.0017),
        "kakadbhitta": (26.6472, 88.1583),
        "birtamod": (26.6428, 87.9919),
        "biratnagar": (26.4525, 87.2718),
        "dharan": (26.8065, 87.2846),
        "itahari": (26.6646, 87.2718),
        "janakpur": (26.7271, 85.9407),
        "birgunj": (27.0136, 84.8775),
        "hetauda": (27.4284, 85.0322),
        "butwal": (27.6866, 83.4323),
        "bhairahawa": (27.5065, 83.4542),
        "lumbini": (27.4833, 83.2767),
        "nepalgunj": (28.0500, 81.6167),
        "dhangadhi": (28.6833, 80.6000),
        "bandipur": (27.9389, 84.4069),
        "gorkha": (28.0000, 84.6333),
        "beni": (28.3444, 83.5653),
        "baglung": (28.2719, 83.5897),
        "tansen": (27.8667, 83.5500),
        "palpa": (27.8667, 83.5500),
        "dhulikhel": (27.6222, 85.5428),
    }

    # Towns inside or bordering the Kathmandu Valley used to distinguish short local transit from highway buses
    KATHMANDU_VALLEY_PLACES = {
        "kathmandu",
        "ktm",
        "lalitpur",
        "patan",
        "bhaktapur",
        "nagarkot",
        "kirtipur",
        "changunarayan",
        "godawari",
        "thamel",
        "bouddha",
        "budhanilkantha",
        "dhulikhel",
    }

    # Map nearby tourist towns and district names to their main DoTM highway bus terminal hub
    DOTM_HUB_ALIASES = {
        "ktm": "Kathmandu",
        "kaski": "Pokhara",
        "sarangkot": "Pokhara",
        "phewa lake": "Pokhara",
        "lakeside": "Pokhara",
        "begnas": "Pokhara",
        "dhampus": "Pokhara",
        "lekhnath": "Pokhara",
        "lakhnath": "Pokhara",
        "chitwan": "Narayangadh",
        "sauraha": "Narayangadh",
        "bharatpur": "Narayangadh",
        "narayangarh": "Narayangadh",
        "meghauli": "Narayangadh",
        "ratnanagar": "Narayangadh",
        "tandi": "Narayangadh",
        "kanyam": "Ilam",
        "antu": "Ilam",
        "shree antu": "Ilam",
        "sandakpur": "Ilam",
        "maipokhari": "Ilam",
        "fikkal": "Ilam",
    }

    # Road distances in km from Pokhara along the Beni-Jomsom mountain corridor into Mustang
    MUSTANG_HIGHWAY_FROM_POKHARA_KM = {
        "mustang": 155.0,
        "jomsom": 155.0,
        "marpha": 150.0,
        "kagbeni": 165.0,
        "muktinath": 176.0,
        "lo manthang": 235.0,
    }

    # Verified Nepal highway distances in km for common city pairs when direct DoTM rows are absent
    KNOWN_HIGHWAY_DISTANCES_KM = {
        ("kathmandu", "narayangadh"): 155.0,
        ("kathmandu", "chitwan"): 155.0,
        ("kathmandu", "sauraha"): 165.0,
        ("kathmandu", "bharatpur"): 152.0,
        ("kathmandu", "meghauli"): 175.0,
        ("pokhara", "sauraha"): 142.0,
        ("pokhara", "chitwan"): 135.0,
        ("pokhara", "bharatpur"): 130.0,
        ("pokhara", "jomsom"): 155.0,
        ("pokhara", "mustang"): 155.0,
        ("pokhara", "muktinath"): 176.0,
        ("pokhara", "lo manthang"): 235.0,
        ("kathmandu", "nagarkot"): 28.0,
        ("kathmandu", "bhaktapur"): 14.0,
        ("kathmandu", "lalitpur"): 8.0,
        ("kathmandu", "patan"): 8.0,
        ("lalitpur", "bhaktapur"): 13.0,
    }

    # Map a town or valley suburb to its nearest official DoTM bus hub for long-distance lookups
    def _resolve_dotm_hub(self, place: str, other_place: str) -> str:
        key = self._normalize_location(place)
        other_key = self._normalize_location(other_place)
        if key in self.DOTM_HUB_ALIASES:
            return self.DOTM_HUB_ALIASES[key]
        if key in self.KATHMANDU_VALLEY_PLACES and other_key not in self.KATHMANDU_VALLEY_PLACES:
            return "Kathmandu"
        return place.strip()

    # Compute the median, 25th-percentile, and 75th-percentile NPR-per-km bus fare from the DoTM dataset
    def _dotm_rate_stats(self) -> tuple[float, float, float]:
        fare_column = self.searcher.VALID_FARE_TYPES[self.fare_type]
        data = self.searcher.route_matrix.data
        rates = []
        for _, row in data.iterrows():
            distance = float(row.get("distance_km") or 0.0)
            fare = float(row.get(fare_column) or 0.0)
            if distance > 0 and fare > 0 and math.isfinite(distance) and math.isfinite(fare):
                rates.append(fare / distance)
        if not rates:
            return 3.8, 3.4, 4.4
        sorted_rates = sorted(rates)
        return (
            statistics.median(sorted_rates),
            sorted_rates[int((len(sorted_rates) - 1) * 0.25)],
            sorted_rates[int((len(sorted_rates) - 1) * 0.75)],
        )

    # Build a two-part route for Mustang trips combining official DoTM bus fare to Pokhara with a mountain jeep leg
    def _mustang_multi_leg_route(self, origin: str, destination: str) -> Optional[dict]:
        orig_key = self._normalize_location(origin)
        dest_key = self._normalize_location(destination)
        dest_is_mustang = dest_key in self.MUSTANG_HIGHWAY_FROM_POKHARA_KM
        orig_is_mustang = orig_key in self.MUSTANG_HIGHWAY_FROM_POKHARA_KM
        if dest_is_mustang == orig_is_mustang:
            return None

        mustang_place = destination if dest_is_mustang else origin
        mustang_key = dest_key if dest_is_mustang else orig_key
        other_place = origin if dest_is_mustang else destination
        other_hub = self._resolve_dotm_hub(other_place, "Pokhara")

        median_rate, _, _ = self._dotm_rate_stats()
        mountain_km = self.MUSTANG_HIGHWAY_FROM_POKHARA_KM[mustang_key]
        mountain_fare = round(mountain_km * median_rate * 2.1, 2)

        legs = []
        total_distance = 0.0
        total_fare = 0.0
        locations = []

        if self._normalize_location(other_hub) != "pokhara":
            pokhara_leg = (
                self.direct(other_hub, "Pokhara")
                if dest_is_mustang
                else self.direct("Pokhara", other_hub)
            )
            if pokhara_leg is not None:
                legs.extend(pokhara_leg["legs"])
                total_distance += float(pokhara_leg["total_distance_km"])
                total_fare += float(pokhara_leg["total_fare_npr"])

        mountain_leg = {
            "dotm_route_id": None,
            "origin": "Pokhara" if dest_is_mustang else mustang_place,
            "destination": mustang_place if dest_is_mustang else "Pokhara",
            "route": (
                f"Pokhara-Beni-{mustang_place} (Mountain Highway Bus/Jeep)"
                if dest_is_mustang
                else f"{mustang_place}-Beni-Pokhara (Mountain Highway Bus/Jeep)"
            ),
            "distance_km": round(mountain_km, 2),
            "fare_npr": mountain_fare,
            "fare_type": self.fare_type,
            "estimated": True,
        }

        if dest_is_mustang:
            legs.append(mountain_leg)
            locations = [origin, "Pokhara", destination] if self._normalize_location(other_hub) != "pokhara" else [origin, destination]
        else:
            legs.insert(0, mountain_leg)
            locations = [origin, "Pokhara", destination] if self._normalize_location(other_hub) != "pokhara" else [origin, destination]

        total_distance = round(total_distance + mountain_km, 2)
        total_fare = round(total_fare + mountain_fare, 2)
        return {
            "rank": 1,
            "transport_type": "bus_and_mountain_jeep",
            "source_type": "dotm_plus_mountain_estimate",
            "estimated": True,
            "fare_available": True,
            "fare_type": self.fare_type,
            "origin": origin,
            "destination": destination,
            "locations": locations,
            "total_legs": len(legs),
            "total_distance_km": total_distance,
            "total_fare_npr": total_fare,
            "score": None,
            "legs": legs,
            "message": "Combines official DoTM highway bus fare to Pokhara with Beni-Jomsom mountain road estimate.",
        }

    # Initialize BeamSearch with fare tier weights and configure the optional Google Routes fallback client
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


    # Search up to top_k ranked DoTM bus paths between origin and destination using BeamSearch
    def recommend(
        self,
        origin: str,
        destination: str,
        top_k: int = 3,
    ) -> list[dict]:

        # Validate origin, destination, and top_k count before searching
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


    # Resolve the single best route using a layered fallback chain (direct DoTM -> hub alias -> Mustang -> BeamSearch -> Dijkstra -> Google Transit -> dataset estimate)
    def best(
        self,
        origin: str,
        destination: str,
        origin_latitude: Optional[float] = None,
        origin_longitude: Optional[float] = None,
        destination_latitude: Optional[float] = None,
        destination_longitude: Optional[float] = None,
    ) -> Optional[dict]:

        # Step 1: Check for an exact direct DoTM bus route first
        direct_route = self.direct(
            origin=origin,
            destination=destination,
        )

        if direct_route is not None:
            return direct_route

        # Step 2: Map nearby tourist towns (such as Kanyam -> Ilam or Chitwan -> Narayangadh) to their DoTM hub
        hub_origin = self._resolve_dotm_hub(origin, destination)
        hub_destination = self._resolve_dotm_hub(destination, origin)
        if (
            self._normalize_location(hub_origin) != self._normalize_location(hub_destination)
            and (
                self._normalize_location(hub_origin) != self._normalize_location(origin)
                or self._normalize_location(hub_destination) != self._normalize_location(destination)
            )
        ):
            hub_direct = self.direct(
                origin=hub_origin,
                destination=hub_destination,
            )
            if hub_direct is not None:
                hub_direct["origin"] = origin
                hub_direct["destination"] = destination
                hub_direct["hub_origin"] = hub_origin
                hub_direct["hub_destination"] = hub_destination
                return hub_direct

        # Step 3: Use the dedicated Pokhara + mountain jeep route when traveling to or from Mustang
        mustang_route = self._mustang_multi_leg_route(origin, destination)
        if mustang_route is not None:
            return mustang_route

        # Step 4: Try multi-leg BeamSearch across the DoTM route matrix
        recommendations = self.recommend(
            origin=origin,
            destination=destination,
            top_k=1,
        )

        # Step 5: Fall back to shortest-fare Dijkstra search, live Google Transit API, or per-km dataset estimation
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
            if live_route is not None and live_route.get("total_fare_npr") is not None:
                return live_route
            dataset_estimate = self._estimate_from_dataset(
                origin,
                destination,
                origin_latitude,
                origin_longitude,
                destination_latitude,
                destination_longitude,
            )
            if dataset_estimate is not None:
                return dataset_estimate
            if live_route is not None:
                return live_route
            # Final safe fallback when neither dataset routes, coordinates, nor live API fares exist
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

    # Query the live Google Routes Transit API when configured and convert units/nanos fare into NPR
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

    # Normalize a city or terminal name by lowercasing, collapsing spaces, and stripping ", nepal"
    @staticmethod
    def _normalize_location(value: str) -> str:
        normalized = " ".join(str(value or "").strip().lower().split())
        for suffix in (", nepal", " nepal"):
            if normalized.endswith(suffix):
                normalized = normalized[:-len(suffix)].strip()
        return normalized

    # Run Dijkstra's shortest-fare search across fuzzy-matched DoTM route nodes when BeamSearch misses
    def _find_dataset_path(self, origin: str, destination: str) -> Optional[dict]:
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

        # Match a query string to the closest terminal key in the DoTM route table
        def resolve_node(query_key: str) -> Optional[str]:
            if query_key in names:
                return query_key
            matches = [
                key for key in names
                if key
                and "one-way" not in key
                and (key in query_key or query_key in key)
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

    # Estimate road distance and bus fare using known Nepal highway distances or Haversine coordinates times median DoTM rate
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

        orig_key = self._normalize_location(origin)
        dest_key = self._normalize_location(destination)
        known_km = (
            self.KNOWN_HIGHWAY_DISTANCES_KM.get((orig_key, dest_key))
            or self.KNOWN_HIGHWAY_DISTANCES_KM.get((dest_key, orig_key))
        )
        is_valley_local = (
            orig_key in self.KATHMANDU_VALLEY_PLACES
            and dest_key in self.KATHMANDU_VALLEY_PLACES
        )
        road_distance = (
            float(known_km)
            if known_km is not None
            else max(8.0, straight_distance * (1.3 if straight_distance <= 15.0 else 1.5))
        )
        rate_per_km, low_rate, high_rate = self._dotm_rate_stats()
        if is_valley_local or straight_distance <= 15.0:
            min_fare = 50.0
        else:
            min_fare = 250.0
        estimated_fare = max(min_fare, round(road_distance * rate_per_km, 2))
        return {
            "rank": 1,
            "transport_type": "local_transit" if (is_valley_local or straight_distance <= 15.0) else "bus",
            "source_type": "dataset_based_estimate",
            "estimated": True,
            "fare_available": True,
            "estimate_method": (
                "Verified Nepal highway distance × median per-km DoTM bus fare."
                if known_km is not None
                else "Approximate road distance (1.5× geodesic distance using trained destination/district coordinates) × median per-km fare from the DoTM dataset."
            ),
            "coordinate_source": "smarttrip_trained_destination_dataset",
            "fare_type": self.fare_type,
            "origin": origin,
            "destination": destination,
            "locations": [origin, destination],
            "total_legs": 1,
            "total_distance_km": round(road_distance, 2),
            "total_fare_npr": estimated_fare,
            "estimated_fare_range_npr": [
                max(min_fare, round(road_distance * low_rate, 2)),
                max(min_fare, round(road_distance * high_rate, 2)),
            ],
            "score": None,
            "legs": [{
                "dotm_route_id": None,
                "origin": origin,
                "destination": destination,
                "route": f"{origin} - {destination} ({'Local Valley Transit' if (is_valley_local or straight_distance <= 15.0) else 'Highway Bus Estimate'})",
                "distance_km": round(road_distance, 2),
                "fare_npr": estimated_fare,
                "fare_type": self.fare_type,
                "estimated": True,
            }],
        }

    # Resolve GPS coordinates for a Nepal city from hub constants, districts.csv, destinations.csv, or gazetteer
    @staticmethod
    def _dataset_coordinates(place: str) -> Optional[tuple[float, float]]:
        data_dir = Path(__file__).resolve().parents[1] / "data" / "processed"
        destinations_path = data_dir / "destinations.csv"
        districts_path = data_dir / "districts.csv"
        query = TransportationService._normalize_location(place)
        if not query:
            return None
        if query in TransportationService.NEPAL_HUB_COORDINATES:
            return TransportationService.NEPAL_HUB_COORDINATES[query]

        # Extract finite (latitude, longitude) tuple from a CSV DataFrame row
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

        try:
            from services.district_boundaries import match_gazetteer_place
            gaz_hit = match_gazetteer_place(place)
            if gaz_hit is not None:
                return float(gaz_hit["latitude"]), float(gaz_hit["longitude"])
        except Exception:
            pass
        return None


    # Look up a single-leg direct DoTM bus route between origin and destination
    def direct(
        self,
        origin: str,
        destination: str,
    ) -> Optional[dict]:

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


    # Convert a BeamSearch TransportPath dataclass into a JSON-ready route dictionary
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


    # Convert a single TransportLeg object into a plain dictionary with rounded km and NPR values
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
