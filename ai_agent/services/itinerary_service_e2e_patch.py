"""
SmartTrip AI - End-to-End Itinerary Pipeline

Drop this into services/itinerary_service.py, or import the
EndToEndItineraryService subclass from this file while testing.

Pipeline:
    RecommendationRanker
        -> GreedyScheduler
        -> ItineraryGA
        -> AccommodationService
        -> TransportationService
        -> BudgetGA
        -> Final itinerary
"""

from typing import Any, Dict, List, Optional

from models.optimization.budget_ga import BudgetGA
from services.accommodation_service import AccommodationService
from services.transportation_service import TransportationService

# Import the existing service so all existing methods remain available.
from services.itinerary_service import ItineraryService


class EndToEndItineraryService(ItineraryService):
    """
    Full SmartTrip pipeline.

    Existing ItineraryService methods are preserved through inheritance.
    """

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
        """
        Generate one coherent end-to-end itinerary.

        user_latitude/user_longitude are the destination coordinates used
        by the recommendation and accommodation engines.
        """

        if not origin:
            raise ValueError("origin is required.")

        if not destination:
            raise ValueError("destination is required.")

        if number_of_days <= 0:
            raise ValueError("number_of_days must be greater than 0.")

        if travelers <= 0:
            raise ValueError("travelers must be greater than 0.")

        if budget <= 0:
            raise ValueError("budget must be greater than 0.")

        if not interests:
            raise ValueError("At least one interest is required.")

        nights = max(1, number_of_days - 1)

        # ---------------------------------------------------------------
        # 1. ACTIVITIES
        # ---------------------------------------------------------------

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

        activity_itinerary = activity_result["optimized_itinerary"]

        # ---------------------------------------------------------------
        # 2. REAL ACCOMMODATION
        # ---------------------------------------------------------------

        accommodation_service = AccommodationService()

        accommodation_results = accommodation_service.recommend(
            destination=destination,
            latitude=user_latitude,
            longitude=user_longitude,
            travelers=travelers,
            nights=nights,
            max_price_npr=hotel_max_price_per_night,
            top_k=1,
            max_distance_km=max_distance_km,
        )

        if not accommodation_results:
            raise RuntimeError(
                f"No suitable accommodation found for {destination}."
            )

        accommodation_result = accommodation_results[0]

        # If the caller did not explicitly choose room count, use the
        # room count selected by AccommodationService.
        selected_rooms = int(
            accommodation_result.get("rooms", rooms or 1)
        )

        if rooms is not None:
            selected_rooms = max(1, int(rooms))

        accommodation_result = dict(accommodation_result)
        accommodation_result["rooms"] = selected_rooms

        # ---------------------------------------------------------------
        # 3. REAL DOTM TRANSPORTATION
        # ---------------------------------------------------------------

        transportation_service = TransportationService(
            fare_type=fare_type
        )

        transportation_result = transportation_service.best(
            origin=origin,
            destination=destination,
        )

        if not transportation_result:
            raise RuntimeError(
                "No official DoTM transportation route found for "
                f"{origin} -> {destination}."
            )

        # ---------------------------------------------------------------
        # 4. BUDGET GA
        # ---------------------------------------------------------------

        budget_ga = BudgetGA(
            population_size=40,
            generations=80,
            mutation_rate=0.15,
            crossover_rate=0.85,
            elite_size=4,
            random_seed=42,
        )

        budget_result = budget_ga.optimize(
            itinerary=activity_itinerary,
            user_budget=budget,
            travelers=travelers,
            rooms=selected_rooms,
            accommodation_result=accommodation_result,
            transportation_result=transportation_result,
        )

        if not budget_result.get("optimized", False):
            raise RuntimeError(
                "Budget GA failed: "
                + str(
                    budget_result.get(
                        "reason",
                        "Unknown reason.",
                    )
                )
            )

        final_itinerary = budget_result["itinerary"]

        # ---------------------------------------------------------------
        # 5. ATTACH REAL DATA TO FINAL ITINERARY
        # ---------------------------------------------------------------

        final_itinerary["origin"] = origin
        final_itinerary["destination"] = destination
        final_itinerary["interests"] = interests
        final_itinerary["season"] = season
        final_itinerary["duration_days"] = number_of_days
        final_itinerary["travelers"] = travelers
        final_itinerary["budget_npr"] = float(budget)

        final_itinerary["transportation"] = transportation_result
        final_itinerary["accommodation"] = accommodation_result

        final_itinerary["recommendations"] = activity_result.get(
            "recommendations",
            [],
        )

        final_itinerary["recommendation_count"] = activity_result.get(
            "recommendation_count",
            0,
        )

        # Keep the optimized activity days as the authoritative schedule.
        final_itinerary["days"] = (
            budget_result["itinerary"].get("days")
            or activity_itinerary.get("days")
            or activity_itinerary.get("itinerary")
            or []
        )

        # ---------------------------------------------------------------
        # 6. SOURCE METADATA
        # ---------------------------------------------------------------

        transport_source = transportation_result.get(
            "source_type",
            "dotm_official_fare",
        )

        accommodation_source = accommodation_result.get(
            "price_source",
            "unknown",
        )

        final_itinerary["sources"] = {
            "transportation": transport_source,
            "accommodation": accommodation_source,
            "activities": "SmartTrip processed recommendation dataset",
            "budget": "SmartTrip Budget Genetic Algorithm",
        }

        # ---------------------------------------------------------------
        # 7. FINAL COST SUMMARY
        # ---------------------------------------------------------------

        optimized_budget = budget_result.get(
            "optimized_budget",
            budget_result.get(
                "budget",
                {},
            ),
        )

        if not isinstance(optimized_budget, dict):
            optimized_budget = {}

        total_cost = float(
            optimized_budget.get(
                "total",
                0.0,
            )
            or 0.0
        )

        final_itinerary["final_budget"] = {
            "user_budget_npr": float(budget),
            "optimized_total_npr": total_cost,
            "remaining_npr": float(budget) - total_cost,
            "within_budget": total_cost <= float(budget) + 0.01,
        }

        return {
            "input": {
                "origin": origin,
                "destination": destination,
                "interests": interests,
                "season": season,
                "number_of_days": number_of_days,
                "travelers": travelers,
                "budget_npr": float(budget),
                "rooms": selected_rooms,
                "user_latitude": user_latitude,
                "user_longitude": user_longitude,
            },
            "transportation": transportation_result,
            "accommodation": accommodation_result,
            "activities": activity_result,
            "budget_optimization": budget_result,
            "final_itinerary": final_itinerary,
            "sources": final_itinerary["sources"],
        }


if __name__ == "__main__":
    print("=" * 90)
    print("SMARTTRIP AI - END-TO-END ITINERARY PIPELINE")
    print("=" * 90)

    service = EndToEndItineraryService()

    # One coherent scenario:
    # Kakadbhitta -> Pokhara, with activity/accommodation coordinates
    # centered on Pokhara.
    result = service.generate_full_itinerary(
        origin="Kakadbhitta",
        destination="Pokhara",
        interests=[
            "nature",
            "adventure",
            "culture",
        ],
        season="autumn",
        number_of_days=3,
        travelers=2,
        budget=30000.0,
        user_latitude=28.2096,
        user_longitude=83.9856,
        rooms=1,
        hotel_max_price_per_night=6000.0,
        max_distance_km=50.0,
        preferred_duration_hours=2.0,
        top_k=20,
        fare_type="normal",
    )

    transport = result["transportation"]
    accommodation = result["accommodation"]
    budget = result["budget_optimization"]
    final_itinerary = result["final_itinerary"]

    print()
    print("REAL TRANSPORTATION")
    print("-" * 90)
    print(
        f"{transport.get('origin')} -> "
        f"{transport.get('destination')}"
    )
    print(
        f"Distance     : "
        f"{transport.get('total_distance_km', 0):,.1f} km"
    )
    print(
        f"Fare/person  : "
        f"NPR {transport.get('total_fare_npr', 0):,.2f}"
    )
    print(
        f"Travelers    : "
        f"{result['input']['travelers']}"
    )
    print(
        f"Total fare   : "
        f"NPR {transport.get('total_fare_npr', 0) * result['input']['travelers']:,.2f}"
    )
    print(
        f"Fare type    : "
        f"{transport.get('fare_type', 'unknown')}"
    )
    print(
        f"Source       : "
        f"{transport.get('source_type', 'unknown')}"
    )

    print()
    print("REAL ACCOMMODATION")
    print("-" * 90)
    print(
        f"Hotel        : "
        f"{accommodation.get('hotel_name', 'Unknown')}"
    )
    print(
        f"Room         : "
        f"{accommodation.get('room_name', 'Unknown')}"
    )
    print(
        f"Rooms        : "
        f"{accommodation.get('rooms', 1)}"
    )
    print(
        f"Price/night  : "
        f"NPR {accommodation.get('price_per_night_npr', accommodation.get('price_per_night', 0)):,.2f}"
    )
    print(
        f"Nights       : "
        f"{accommodation.get('nights', 0)}"
    )
    print(
        f"Total        : "
        f"NPR {accommodation.get('total_cost_npr', accommodation.get('total_cost', 0)):,.2f}"
    )
    print(
        f"Source       : "
        f"{accommodation.get('price_source', 'unknown')}"
    )

    print()
    print("ACTIVITY ITINERARY")
    print("-" * 90)
    print(
        f"Recommendations : "
        f"{len(result['activities'].get('recommendations', []))}"
    )

    for day in final_itinerary.get("days", []):
        day_number = day.get("day", "?")
        print(f"\nDay {day_number}")

        items = (
            day.get("activities")
            or day.get("attractions")
            or day.get("schedule")
            or day.get("items")
            or []
        )

        for item in items:
            if isinstance(item, str):
                name = item
            elif isinstance(item, dict):
                name = (
                    item.get("attraction_name")
                    or item.get("activity_name")
                    or item.get("name")
                    or item.get("title")
                    or "Unknown"
                )
            else:
                name = str(item)

            print(f"  - {name}")

    print()
    print("BUDGET GA")
    print("-" * 90)

    optimized = budget.get(
        "optimized_budget",
        budget.get("budget", {}),
    )

    if not isinstance(optimized, dict):
        optimized = {}

    for key in (
        "accommodation",
        "food",
        "transport",
        "attractions",
        "miscellaneous",
    ):
        print(
            f"{key.title():<18}: "
            f"NPR {optimized.get(key, 0):,.2f}"
        )

    total = optimized.get("total", 0.0) or 0.0

    print(f"{'TOTAL':<18}: NPR {total:,.2f}")
    print(
        f"{'USER BUDGET':<18}: "
        f"NPR {budget.get('user_budget_npr', 30000):,.2f}"
    )
    print(
        f"{'WITHIN BUDGET':<18}: "
        f"{total <= budget.get('user_budget_npr', 30000) + 0.01}"
    )

    print()
    print("FINAL PIPELINE COMPLETE")
    print("=" * 90)
