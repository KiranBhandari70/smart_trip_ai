from typing import Optional

from services.transportation_service import TransportationService
from services.budget_service import BudgetService
from models.recommendation.recommendation_ranker import RecommendationRanker
from models.optimization.greedy_scheduler import GreedyScheduler
from models.optimization.itinerary_ga import ItineraryGA
from typing import Any, Dict, List, Optional
from services.accommodation_service import AccommodationService
from models.optimization.budget_ga import BudgetGA
from services.destination_scope import validate_trained_destination


MAX_ATTRACTIONS_PER_DAY = 6


def _empty_day(day_number: int) -> dict:
    return {
        "day": day_number,
        "items": [],
        "total_attractions": 0,
        "total_distance_km": 0.0,
        "total_travel_time_hours": 0.0,
        "total_visit_time_hours": 0.0,
        "interests_covered": [],
    }


def _ensure_day_count(itinerary: Any, number_of_days: int) -> dict:
    """Keep a day-wise schedule aligned with the requested trip length."""
    if not isinstance(itinerary, dict):
        itinerary = {}
    days = itinerary.get("days") or itinerary.get("itinerary") or []
    if not isinstance(days, list):
        days = []
    normalized = [day if isinstance(day, dict) else {} for day in days]
    while len(normalized) < number_of_days:
        normalized.append(_empty_day(len(normalized) + 1))
    normalized = normalized[:number_of_days]
    for index, day in enumerate(normalized, start=1):
        day["day"] = index
        items = day.get("items")
        if not isinstance(items, list):
            activities = day.get("activities")
            day["items"] = activities if isinstance(activities, list) else []
        day["total_attractions"] = len(day["items"])
    itinerary["days"] = normalized
    itinerary["number_of_days"] = number_of_days
    itinerary["total_attractions"] = sum(
        len(day.get("items") or []) for day in normalized
    )
    return itinerary


class ItineraryService:
    """
    Main service responsible for constructing a Smart Trip itinerary.

    Transportation is obtained from the official DoTM fare dataset
    through TransportationService.
    """

    def __init__(
        self,
        transport_service: Optional[TransportationService] = None,
    ):
        self.transport_service = (
            transport_service or TransportationService()
        )

        # ------------------------------------------------------------------
    # ATTRACTIONS / ACTIVITIES
    # ------------------------------------------------------------------

    def generate_activity_itinerary(
        self,
        destination: str,
        interests: list[str],
        season: str,
        number_of_days: int,
        user_latitude: float,
        user_longitude: float,
        max_distance_km: float = 50.0,
        preferred_duration_hours: float = 2.0,
        top_k: int = 20,
    ):
        """
        Generate a destination-specific activity itinerary.

        Pipeline:
            RecommendationRanker
                ↓
            KNN + Clustering + Ranking
                ↓
            GreedyScheduler
                ↓
            ItineraryGA
        """

        if not destination:
            raise ValueError("Destination is required.")

        if number_of_days <= 0:
            raise ValueError("number_of_days must be greater than 0.")

        ranker = RecommendationRanker()
        validate_trained_destination(ranker, destination)

        capacity = max(1, number_of_days * MAX_ATTRACTIONS_PER_DAY)
        effective_top_k = min(int(top_k), capacity)

        ranked_recommendations = ranker.rank(
            interests=interests,
            destination=destination,
            season=season,
            user_latitude=user_latitude,
            user_longitude=user_longitude,
            max_distance_km=max_distance_km,
            preferred_duration_hours=preferred_duration_hours,
            top_k=effective_top_k,
        )

        if not ranked_recommendations:
            raise RuntimeError(
                f"No activity recommendations found for {destination}."
            )

        scheduler = GreedyScheduler(
            max_attractions_per_day=MAX_ATTRACTIONS_PER_DAY,
        )

        candidates = list(ranked_recommendations)
        scheduled_itinerary = None
        last_error: Optional[Exception] = None
        while candidates:
            try:
                scheduled_itinerary = scheduler.schedule(
                    ranked_attractions=candidates,
                    number_of_days=number_of_days,
                    start_latitude=user_latitude,
                    start_longitude=user_longitude,
                )
                if scheduled_itinerary.get("success") is False:
                    raise RuntimeError(
                        scheduled_itinerary.get("message")
                        or "Scheduling failed."
                    )
                break
            except (ValueError, RuntimeError) as exc:
                last_error = exc
                candidates = candidates[:-1]

        if scheduled_itinerary is None:
            raise RuntimeError(
                str(last_error)
                if last_error
                else f"No activity recommendations found for {destination}."
            )

        scheduled_itinerary = _ensure_day_count(
            scheduled_itinerary,
            number_of_days,
        )

        itinerary_ga = ItineraryGA(
            population_size=40,
            generations=80,
            mutation_rate=0.15,
            crossover_rate=0.85,
            elite_size=4,
            random_seed=42,
        )

        optimization_result = itinerary_ga.optimize(
            itinerary=scheduled_itinerary,
            requested_interests=interests,
        )

        if optimization_result.get("optimized"):
            optimized_itinerary = _ensure_day_count(
                optimization_result.get("itinerary") or scheduled_itinerary,
                number_of_days,
            )
        else:
            # A single attraction, or a GA timeout, must still yield a trip.
            optimized_itinerary = scheduled_itinerary

        return {
            "destination": destination,
            "interests": interests,
            "season": season,
            "number_of_days": number_of_days,
            "recommendations": candidates or ranked_recommendations,
            "scheduled_itinerary": scheduled_itinerary,
            "optimized_itinerary": optimized_itinerary,
            "recommendation_count": len(candidates or ranked_recommendations),
        }

    # ------------------------------------------------------------------
    # ADD ACTIVITIES TO EXISTING ITINERARY
    # ------------------------------------------------------------------

    def add_activities(
        self,
        itinerary: dict,
        activity_result: dict,
    ):
        """
        Attach optimized activities to the main itinerary.
        """

        optimized = activity_result.get(
            "optimized_itinerary",
            {},
        )

        days = (
            optimized.get("days")
            or optimized.get("itinerary")
            or []
        )

        itinerary["days"] = days

        itinerary["recommendations"] = activity_result.get(
            "recommendations",
            [],
        )

        itinerary["recommendation_count"] = activity_result.get(
            "recommendation_count",
            0,
        )

        return itinerary
    
    def generate_full_itinerary(
    self,
    *,
    origin: str,
    destination: str,
    interests: List[str],
    season: str,
    number_of_days: int,
    travelers: int,
    budget: float,
    user_latitude: float,
    user_longitude: float,
    rooms: Optional[int] = None,
    hotel_max_price_per_night: float = 6000.0,
    max_distance_km: float = 50.0,
    preferred_duration_hours: float = 2.0,
    top_k: int = 20,
    fare_type: str = "normal",
    ) -> Dict[str, Any]:

        if not origin:
            raise ValueError("Origin is required.")

        if not destination:
            raise ValueError("Destination is required.")

        if travelers <= 0:
            raise ValueError("travelers must be greater than 0.")

        if number_of_days <= 0:
            raise ValueError("number_of_days must be greater than 0.")

        if budget <= 0:
            raise ValueError("budget must be greater than 0.")

        if rooms is None:
            rooms = max(1, (travelers + 1) // 2)

        nights = max(1, number_of_days - 1)

        # ---------------------------------------------------------
        # 1. ACTIVITY / ITINERARY GENERATION
        # ---------------------------------------------------------
        activity_result = self.generate_activity_itinerary(
            destination=destination,
            interests=interests,
            season=season,
            number_of_days=number_of_days,
            user_latitude=user_latitude,
            user_longitude=user_longitude,
            max_distance_km=max_distance_km,
            preferred_duration_hours=preferred_duration_hours,
            top_k=top_k,
        )

        # ---------------------------------------------------------
        # 2. ACCOMMODATION
        # ---------------------------------------------------------
        accommodation_service = AccommodationService()

        accommodation_result = accommodation_service.recommend(
            destination=destination,
            latitude=user_latitude,
            longitude=user_longitude,
            travelers=travelers,
            nights=nights,
            max_price_npr=hotel_max_price_per_night,
            top_k=1,
            max_distance_km=max_distance_km,
        )

        if not accommodation_result:
            raise RuntimeError(
                f"No accommodation found for {destination}."
            )

        # AccommodationService may return a list.
        if isinstance(accommodation_result, list):
            if not accommodation_result:
                raise RuntimeError(
                    f"No accommodation found for {destination}."
                )
            selected_accommodation = accommodation_result[0]
        else:
            selected_accommodation = accommodation_result

        # ---------------------------------------------------------
        # 3. TRANSPORTATION
        # ---------------------------------------------------------
        transportation_service = TransportationService(
            fare_type=fare_type
        )

        transportation_result = transportation_service.best(
            origin=origin,
            destination=destination,
        )

        if not transportation_result:
            raise RuntimeError(
                f"No official DoTM transportation route found for "
                f"{origin} -> {destination}."
            )

        # ---------------------------------------------------------
        # 4. BUDGET GENETIC ALGORITHM
        # ---------------------------------------------------------
        budget_ga = BudgetGA(
            population_size=40,
            generations=80,
            mutation_rate=0.15,
            crossover_rate=0.85,
            elite_size=4,
            random_seed=42,
        )

        budget_result = budget_ga.optimize(
            itinerary=activity_result["optimized_itinerary"],
            user_budget=budget,
            travelers=travelers,
            rooms=rooms,
            accommodation_result=selected_accommodation,
            transportation_result=transportation_result,
        )

        if budget_result.get("optimized") is False:
            raise RuntimeError(
                "Budget constraints cannot be satisfied: "
                + str(budget_result.get("reason", "unknown budget constraint"))
            )

        # ---------------------------------------------------------
        # 5. BUILD FINAL ITINERARY
        # ---------------------------------------------------------
        final_itinerary = budget_result.get(
            "final_itinerary",
            budget_result.get("itinerary", {}),
        )

        if not isinstance(final_itinerary, dict):
            final_itinerary = {}

        final_itinerary["origin"] = origin
        final_itinerary["destination"] = destination
        final_itinerary["interests"] = interests
        final_itinerary["season"] = season
        final_itinerary["duration_days"] = number_of_days
        final_itinerary["travelers"] = travelers
        final_itinerary["budget_npr"] = budget

        final_itinerary["transportation"] = transportation_result
        final_itinerary["accommodation"] = selected_accommodation

        padded = _ensure_day_count(
            {
                "days": activity_result["optimized_itinerary"].get(
                    "days",
                    activity_result["optimized_itinerary"].get(
                        "itinerary",
                        [],
                    ),
                )
            },
            number_of_days,
        )
        final_itinerary["days"] = padded["days"]
        final_itinerary["total_attractions"] = padded["total_attractions"]

        # ---------------------------------------------------------
        # 6. SOURCE METADATA
        # ---------------------------------------------------------
        sources = {
            "transportation": transportation_result.get(
                "source_type",
                "dotm_official_fare",
            ),
            "accommodation": selected_accommodation.get(
                "price_source",
                "verified_accommodation_dataset",
            ),
            "activities": "smarttrip_recommendation_dataset",
            "budget_optimization": "genetic_algorithm",
        }

        return {
            "input": {
                "origin": origin,
                "destination": destination,
                "interests": interests,
                "season": season,
                "number_of_days": number_of_days,
                "travelers": travelers,
                "budget_npr": budget,
                "rooms": rooms,
            },
            "transportation": transportation_result,
            "accommodation": selected_accommodation,
            "activities": activity_result,
            "budget_optimization": budget_result,
            "final_itinerary": final_itinerary,
            "sources": sources,
        }

    # ------------------------------------------------------------------
    # BUDGET
    # ------------------------------------------------------------------

    def calculate_budget(
        self,
        itinerary: dict,
        travelers: int,
        nights: int,
        accommodation: Optional[dict] = None,
        food: Optional[dict] = None,
        attractions: Optional[list[dict]] = None,
    ):
        """
        Calculate the verified budget for an itinerary.

        Transportation uses the real DoTM fare returned by
        TransportationService.
        """

        budget_service = BudgetService(
            travelers=travelers,
            nights=nights,
        )

        transportation = None

        if itinerary.get("transportation"):
            transportation = itinerary["transportation"][0]

        result = budget_service.calculate(
            accommodation=accommodation,
            food=food,
            transport=None,
            attractions=attractions,
        )

        # --------------------------------------------------------------
        # REAL DoTM TRANSPORTATION
        # --------------------------------------------------------------

        if transportation:
            transport_result = (
                budget_service.transportation_result_cost(
                    transportation
                )
            )

            result["components"]["transport"] = transport_result

        # --------------------------------------------------------------
        # RECALCULATE TOTALS
        # --------------------------------------------------------------

        available_components = [
            component
            for component in result["components"].values()
            if component["available"]
        ]

        if not available_components:
            result["available"] = False
            result["total_min_npr"] = None
            result["total_expected_npr"] = None
            result["total_max_npr"] = None

            return result

        result["available"] = True

        result["total_min_npr"] = round(
            sum(
                component["min_npr"]
                for component in available_components
            ),
            2,
        )

        result["total_expected_npr"] = round(
            sum(
                component["expected_npr"]
                for component in available_components
            ),
            2,
        )

        result["total_max_npr"] = round(
            sum(
                component["max_npr"]
                for component in available_components
            ),
            2,
        )

        return result

    # ------------------------------------------------------------------
    # TRANSPORTATION
    # ------------------------------------------------------------------

    def get_transportation(
        self,
        origin: str,
        destination: str,
        top_k: int = 3,
        fare_type: str = "normal",
    ):
        """
        Get real transportation routes between two locations.

        Data source:
            Official Department of Transport Management (DoTM)
            passenger fare dataset.
        """

        # TransportationService is configured with the fare type,
        # therefore create a service for the requested fare type.
        if fare_type != self.transport_service.fare_type:
            service = TransportationService(
                beam_width=self.transport_service.searcher.beam_width,
                max_legs=self.transport_service.searcher.max_legs,
                fare_type=fare_type,
                fare_weight=self.transport_service.searcher.fare_weight,
                distance_weight=self.transport_service.searcher.distance_weight,
            )
        else:
            service = self.transport_service

        return service.recommend(
            origin=origin,
            destination=destination,
            top_k=top_k,
        )

    def get_best_transportation(
        self,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Return the best available transportation route.

        The requested fare type is actually applied.
        """

        if fare_type != self.transport_service.fare_type:
            service = TransportationService(
                beam_width=self.transport_service.searcher.beam_width,
                max_legs=self.transport_service.searcher.max_legs,
                fare_type=fare_type,
                fare_weight=self.transport_service.searcher.fare_weight,
                distance_weight=self.transport_service.searcher.distance_weight,
            )
        else:
            service = self.transport_service

        return service.best(
            origin=origin,
            destination=destination,
        )

    def get_direct_transportation(
        self,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Return a direct DoTM route if one exists.
        """

        if fare_type != self.transport_service.fare_type:
            service = TransportationService(
                beam_width=self.transport_service.searcher.beam_width,
                max_legs=self.transport_service.searcher.max_legs,
                fare_type=fare_type,
                fare_weight=self.transport_service.searcher.fare_weight,
                distance_weight=self.transport_service.searcher.distance_weight,
            )
        else:
            service = self.transport_service

        return service.direct(
            origin=origin,
            destination=destination,
        )

    # ------------------------------------------------------------------
    # TRANSPORTATION FOR ITINERARY
    # ------------------------------------------------------------------

    def add_transportation(
        self,
        itinerary: dict,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Add transportation information to an itinerary.

        total_fare_npr returned by TransportationService is the
        fare per traveler. The itinerary total is calculated using
        the number of travelers.
        """

        transport = self.get_best_transportation(
            origin=origin,
            destination=destination,
            fare_type=fare_type,
        )

        if transport is None:
            return itinerary

        if "transportation" not in itinerary:
            itinerary["transportation"] = []

        itinerary["transportation"].append(transport)

        travelers = max(
            1,
            int(itinerary.get("travelers", 1)),
        )

        route_cost = (
            float(transport["total_fare_npr"])
            * travelers
        )

        current_cost = float(
            itinerary.get(
                "total_transport_cost_npr",
                0.0,
            )
        )

        itinerary["total_transport_cost_npr"] = (
            current_cost + route_cost
        )

        return itinerary

    # ------------------------------------------------------------------
    # COMPLETE TRANSPORT CHAIN
    # ------------------------------------------------------------------

    def build_transport_chain(
        self,
        locations: list[str],
        fare_type: str = "normal",
    ):
        """
        Build transportation between consecutive itinerary locations.

        Example:

            Kathmandu
                ↓
            Pokhara
                ↓
            Sarangkot
        """

        routes = []

        if len(locations) < 2:
            return routes

        for i in range(len(locations) - 1):
            origin = locations[i]
            destination = locations[i + 1]

            route = self.get_best_transportation(
                origin=origin,
                destination=destination,
                fare_type=fare_type,
            )

            if route is None:
                continue

            routes.append(route)

        return routes

    # ------------------------------------------------------------------
    # ITINERARY TRANSPORT COST
    # ------------------------------------------------------------------

    def calculate_transport_cost(
        self,
        routes: list[dict],
        travelers: int = 1,
    ) -> float:
        """
        Calculate total transportation cost for all routes.

        TransportationService returns fare per traveler.
        """

        travelers = max(1, int(travelers))

        per_person_total = sum(
            float(route.get("total_fare_npr", 0))
            for route in routes
        )

        return round(
            per_person_total * travelers,
            2,
        )

    # ------------------------------------------------------------------
    # SIMPLE ITINERARY CREATION
    # ------------------------------------------------------------------

    def create_basic_itinerary(
        self,
        origin: str,
        destination: str,
        duration_days: int,
        travelers: int = 1,
        budget_npr: float = 0.0,
        fare_type: str = "normal",
    ):
        """
        Create the initial itinerary structure.

        Transportation comes from the official DoTM dataset.
        """

        travelers = max(1, int(travelers))
        duration_days = max(1, int(duration_days))

        itinerary = {
            "origin": origin,
            "destination": destination,
            "duration_days": duration_days,
            "travelers": travelers,
            "budget_npr": float(budget_npr),
            "transportation": [],
            "days": [],
            "total_transport_cost_npr": 0.0,
            "total_accommodation_cost_npr": 0.0,
            "total_food_cost_npr": 0.0,
            "total_activity_cost_npr": 0.0,
            "total_cost_npr": 0.0,
        }

        route = self.get_best_transportation(
            origin=origin,
            destination=destination,
            fare_type=fare_type,
        )

        if route is not None:
            itinerary["transportation"].append(route)

            itinerary["total_transport_cost_npr"] = (
                float(route["total_fare_npr"])
                * travelers
            )

        return itinerary


# ----------------------------------------------------------------------
# MANUAL TEST
# ----------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 80)
    print("SMARTTRIP AI - ITINERARY SERVICE")
    print("=" * 80)

    service = ItineraryService()

    print("\nTesting:")
    print("Kakadbhitta -> Pokhara")
    print("-" * 80)

    # --------------------------------------------------------------
    # Test 1: 2 travelers, normal fare
    # --------------------------------------------------------------

    itinerary = service.create_basic_itinerary(
        origin="Kakadbhitta",
        destination="Pokhara",
        duration_days=3,
        travelers=2,
        budget_npr=30000,
        fare_type="normal",
    )

    print("\nITINERARY")
    print("-" * 80)

    print(f"Origin       : {itinerary['origin']}")
    print(f"Destination  : {itinerary['destination']}")
    print(f"Duration     : {itinerary['duration_days']} days")
    print(f"Travelers    : {itinerary['travelers']}")
    print(f"Budget       : NPR {itinerary['budget_npr']:,.2f}")

    # --------------------------------------------------------------
    # Transportation
    # --------------------------------------------------------------

    print("\nTRANSPORTATION")
    print("-" * 80)

    for route in itinerary["transportation"]:

        print(
            f"{route['origin']} -> "
            f"{route['destination']}"
        )

        print(
            f"Distance     : "
            f"{route['total_distance_km']} km"
        )

        print(
            f"Fare/person  : "
            f"NPR {route['total_fare_npr']:,.2f}"
        )

        print(
            f"Travelers    : "
            f"{itinerary['travelers']}"
        )

        print(
            f"Total fare   : "
            f"NPR {itinerary['total_transport_cost_npr']:,.2f}"
        )

        print(
            f"Fare type    : "
            f"{route['fare_type']}"
        )

        print(
            f"Source       : "
            f"{route['source_type']}"
        )

    # --------------------------------------------------------------
    # Test transport cost independently
    # --------------------------------------------------------------

    transport_cost = service.calculate_transport_cost(
        itinerary["transportation"],
        travelers=itinerary["travelers"],
    )

    print(
        f"\nCalculated transport cost : "
        f"NPR {transport_cost:,.2f}"
    )

    # --------------------------------------------------------------
    # Budget
    # --------------------------------------------------------------

    print("\nBUDGET")
    print("-" * 80)

    budget = service.calculate_budget(
        itinerary=itinerary,
        travelers=2,
        nights=2,
    )

    transport = budget["components"]["transport"]

    print(
        f"Transport source : "
        f"{transport.get('source')}"
    )

    print(
        f"Fare type        : "
        f"{transport.get('fare_type')}"
    )

    print(
        f"Distance         : "
        f"{transport.get('distance_km')} km"
    )

    print(
        f"Transport total  : "
        f"NPR {transport['expected_npr']:,.2f}"
    )

    print(
        f"Budget available : "
        f"{budget['available']}"
    )

    print(
        f"Expected total   : "
        f"NPR {budget['total_expected_npr']:,.2f}"
    )

        # --------------------------------------------------------------
    # ACTIVITY RECOMMENDATION + SCHEDULING
    # --------------------------------------------------------------

    print("\nACTIVITY RECOMMENDATION")
    print("-" * 80)

    activity_result = service.generate_activity_itinerary(
        destination="Lalitpur",
        interests=["culture", "heritage"],
        season="autumn",
        number_of_days=2,
        user_latitude=27.6667,
        user_longitude=85.3333,
        max_distance_km=50,
        preferred_duration_hours=2.0,
        top_k=20,
    )

    print(
        f"Recommendations : "
        f"{activity_result['recommendation_count']}"
    )

    optimized = activity_result["optimized_itinerary"]

    days = (
        optimized.get("days")
        or optimized.get("itinerary")
        or []
    )

    print(
        f"Scheduled days  : "
        f"{len(days)}"
    )

    for index, day in enumerate(days, start=1):

        print(f"\nDay {index}")

        items = (
            day.get("attractions")
            or day.get("items")
            or day.get("places")
            or day.get("stops")
            or []
        )

        for item in items:

            if isinstance(item, dict):
                name = (
                    item.get("attraction_name")
                    or item.get("name")
                    or item.get("place_name")
                    or "Unknown"
                )
            else:
                name = str(item)

            print(f"  - {name}")

    print("\n" + "=" * 80)
    print("ITINERARY SERVICE TEST COMPLETE")
    print("=" * 80)
