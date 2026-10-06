"""
SmartTrip AI
Budget Service

All prices must originate from:
    1. Live API
    2. Official dataset
    3. Verified source-backed dataset

This service NEVER invents prices.
"""

from typing import Any, Dict, List


class BudgetService:

    def __init__(
        self,
        travelers: int,
        nights: int,
        rooms: int = 1,
    ):
        self.travelers = max(
            int(travelers),
            1,
        )

        self.nights = max(
            int(nights),
            0,
        )

        self.rooms = max(
            int(rooms),
            1,
        )

    # ------------------------------------------------------------
    # Accommodation
    # ------------------------------------------------------------

    def accommodation_cost(
        self,
        accommodation: Dict[str, Any],
    ) -> Dict[str, Any]:

        price = (
            accommodation.get(
                "price_total"
            )
            or accommodation.get(
                "price_book"
            )
            or accommodation.get(
                "price_base"
            )
        )

        if price is None:
            return self._unavailable(
                "Accommodation price unavailable"
            )

        total = (
            float(price)
            * self.nights
        )

        return {
            "available": True,
            "min_npr": total,
            "expected_npr": total,
            "max_npr": total,
            "currency": accommodation.get(
                "currency",
                "NPR",
            ),
            "source": accommodation.get(
                "source"
            ),
            "confidence": accommodation.get(
                "confidence",
                0.95,
            ),
        }

    # ------------------------------------------------------------
    # Price range
    # ------------------------------------------------------------

    def price_range(
        self,
        min_price: float,
        max_price: float,
        quantity: int = 1,
    ) -> Dict[str, Any]:

        min_total = (
            float(min_price)
            * quantity
        )

        max_total = (
            float(max_price)
            * quantity
        )

        expected = (
            min_total + max_total
        ) / 2

        return {
            "available": True,
            "min_npr": min_total,
            "expected_npr": expected,
            "max_npr": max_total,
        }

    # ------------------------------------------------------------
    # Food
    # ------------------------------------------------------------

    def food_cost(
        self,
        min_per_person_day: float,
        max_per_person_day: float,
    ) -> Dict[str, Any]:

        quantity = (
            self.travelers
            * max(self.nights, 1)
        )

        return self.price_range(
            min_per_person_day,
            max_per_person_day,
            quantity,
        )

    # ------------------------------------------------------------
    # Transport
    # ------------------------------------------------------------

    def transport_cost(
        self,
        min_per_person: float,
        max_per_person: float,
        trips: int = 1,
    ) -> Dict[str, Any]:

        quantity = (
            self.travelers
            * max(trips, 1)
        )

        return self.price_range(
            min_per_person,
            max_per_person,
            quantity,
        )

    # ------------------------------------------------------------
    # Attraction
    # ------------------------------------------------------------

    def attraction_cost(
        self,
        fee_per_person: float,
        visits: int = 1,
    ) -> Dict[str, Any]:

        quantity = (
            self.travelers
            * max(visits, 1)
        )

        return self.price_range(
            fee_per_person,
            fee_per_person,
            quantity,
        )

    # ------------------------------------------------------------
    # Complete budget
    # ------------------------------------------------------------

    def calculate(
        self,
        accommodation: Dict[str, Any] | None = None,
        food: Dict[str, Any] | None = None,
        transport: Dict[str, Any] | None = None,
        attractions: List[
            Dict[str, Any]
        ] | None = None,
    ) -> Dict[str, Any]:

        accommodation_result = (
            self.accommodation_cost(
                accommodation
            )
            if accommodation
            else self._unavailable(
                "Accommodation price unavailable"
            )
        )

        food_result = (
            self.food_cost(
                food["min_per_person_day"],
                food["max_per_person_day"],
            )
            if food
            else self._unavailable(
                "Food price unavailable"
            )
        )

        transport_result = (
            self.transport_cost(
                transport["min_per_person"],
                transport["max_per_person"],
                transport.get(
                    "trips",
                    1,
                ),
            )
            if transport
            else self._unavailable(
                "Transport price unavailable"
            )
        )

        attraction_result = self._calculate_attractions(
            attractions or []
        )

        components = {
            "accommodation": accommodation_result,
            "food": food_result,
            "transport": transport_result,
            "attractions": attraction_result,
        }

        available_components = [
            item
            for item in components.values()
            if item["available"]
        ]

        if not available_components:
            return {
                "available": False,
                "components": components,
                "total_min_npr": None,
                "total_expected_npr": None,
                "total_max_npr": None,
            }

        total_min = sum(
            item["min_npr"]
            for item in available_components
        )

        total_expected = sum(
            item["expected_npr"]
            for item in available_components
        )

        total_max = sum(
            item["max_npr"]
            for item in available_components
        )

        return {
            "available": True,

            "components": components,

            "total_min_npr": round(
                total_min,
                2,
            ),

            "total_expected_npr": round(
                total_expected,
                2,
            ),

            "total_max_npr": round(
                total_max,
                2,
            ),
        }

    # ------------------------------------------------------------
    # Attractions
    # ------------------------------------------------------------

    def _calculate_attractions(
        self,
        attractions: List[
            Dict[str, Any]
        ],
    ) -> Dict[str, Any]:

        total = 0.0
        count = 0

        for attraction in attractions:

            fee = attraction.get(
                "fee_npr"
            )

            if fee is None:
                continue

            total += (
                float(fee)
                * self.travelers
            )

            count += 1

        if count == 0:
            return self._unavailable(
                "No verified attraction fees"
            )

        return {
            "available": True,
            "min_npr": total,
            "expected_npr": total,
            "max_npr": total,
            "source": (
                "Official attraction fee sources"
            ),
            "confidence": 0.95,
        }

    # ------------------------------------------------------------
    # Real transportation result
    # ------------------------------------------------------------

        # ------------------------------------------------------------
    # Real transportation result
    # ------------------------------------------------------------

    def transportation_result_cost(
        self,
        transportation: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Convert TransportationService output into a budget component.

        Transportation price comes directly from the official
        DoTM passenger fare dataset.
        """

        if not transportation:
            return self._unavailable(
                "Transportation price unavailable"
            )

        total_fare = transportation.get(
            "total_fare_npr"
        )

        if total_fare is None:
            return self._unavailable(
                "Transportation fare unavailable"
            )

        total_fare = float(total_fare)

        if total_fare < 0:
            return self._unavailable(
                "Invalid transportation fare"
            )

        total = (
            total_fare
            * self.travelers
        )

        return {
            "available": True,
            "min_npr": total,
            "expected_npr": total,
            "max_npr": total,
            "currency": "NPR",
            "source": transportation.get(
                "source_type",
                "dotm_official_fare",
            ),
            "fare_type": transportation.get(
                "fare_type",
                "normal",
            ),
            "transport_type": transportation.get(
                "transport_type",
                "bus",
            ),
            "distance_km": transportation.get(
                "total_distance_km",
                0.0,
            ),
            "legs": transportation.get(
                "total_legs",
                0,
            ),
        }
    # ------------------------------------------------------------
    # No price available
    # ------------------------------------------------------------

    @staticmethod
    def _unavailable(
        reason: str,
    ) -> Dict[str, Any]:

        return {
            "available": False,
            "min_npr": None,
            "expected_npr": None,
            "max_npr": None,
            "reason": reason,
        }