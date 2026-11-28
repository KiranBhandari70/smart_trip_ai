import os
import sys
import math
import pandas as pd


# ============================================================
# PATH SETUP
# ============================================================

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
AI_AGENT_DIR = os.path.abspath(
    os.path.join(CURRENT_DIR, "..")
)

if AI_AGENT_DIR not in sys.path:
    sys.path.insert(0, AI_AGENT_DIR)


# ============================================================
# IMPORT MODEL
# ============================================================

from models.recommendation.accommodation_knn import AccommodationKNN


# ============================================================
# ACCOMMODATION SERVICE
# ============================================================

class AccommodationService:

    def __init__(self):
        """
        Service layer between:

            User Preferences
                    ↓
            AccommodationKNN
                    ↓
            Room Selection
                    ↓
            Cost Calculation
                    ↓
            Budget System

        This service does NOT generate accommodation prices.

        Prices come from the validated Yatra For Fun room dataset
        through AccommodationKNN.
        """

        self.model = AccommodationKNN()


    # ========================================================
    # NORMALIZATION
    # ========================================================

    @staticmethod
    def _safe_int(value, default=0):
        try:
            value = int(value)

            if value < 0:
                return default

            return value

        except (TypeError, ValueError):
            return default


    @staticmethod
    def _safe_float(value, default=None):
        try:
            value = float(value)

            if not math.isfinite(value):
                return default

            return value

        except (TypeError, ValueError):
            return default


    @staticmethod
    def _clean_text(value):
        if value is None:
            return ""

        if pd.isna(value):
            return ""

        return str(value).strip()


    # ========================================================
    # ROOM COUNT
    # ========================================================

    def calculate_required_rooms(
        self,
        travelers,
        room_capacity,
    ):
        """
        Calculate how many rooms are required.

        Example:

            2 travelers / capacity 2 = 1 room
            4 travelers / capacity 2 = 2 rooms
            5 travelers / capacity 2 = 3 rooms
            6 travelers / capacity 4 = 2 rooms
        """

        travelers = self._safe_int(
            travelers,
            default=1,
        )

        room_capacity = self._safe_int(
            room_capacity,
            default=0,
        )

        if travelers <= 0:
            raise ValueError(
                "Travelers must be greater than 0."
            )

        if room_capacity <= 0:
            raise ValueError(
                "Room capacity must be greater than 0."
            )

        return math.ceil(
            travelers / room_capacity
        )


    # ========================================================
    # ROOM AVAILABILITY
    # ========================================================

    def calculate_available_rooms(
        self,
        room,
    ):
        """
        Read available quantity from the actual room record.

        Unknown quantity is treated as unavailable for
        multi-room allocation rather than inventing inventory.
        """

        quantity = self._safe_int(
            room.get("quantity"),
            default=0,
        )

        availability = self._clean_text(
            room.get("availability")
        ).lower()

        if availability == "inactive":
            return 0

        if quantity <= 0:
            return 0

        return quantity


    # ========================================================
    # ROOM COST
    # ========================================================

    def calculate_room_cost(
        self,
        price_per_night,
        rooms,
        nights,
    ):
        """
        Calculate:

            nightly accommodation cost
            = price × number of rooms

            total accommodation cost
            = nightly cost × number of nights
        """

        price = self._safe_float(
            price_per_night,
            default=None,
        )

        if price is None or price <= 0:
            raise ValueError(
                "Accommodation price must be greater than 0."
            )

        rooms = self._safe_int(
            rooms,
            default=1,
        )

        nights = self._safe_int(
            nights,
            default=1,
        )

        if rooms <= 0:
            raise ValueError(
                "Rooms must be greater than 0."
            )

        if nights <= 0:
            raise ValueError(
                "Nights must be greater than 0."
            )

        nightly_cost = price * rooms

        total_cost = nightly_cost * nights

        return {
            "price_per_night_npr": round(price, 2),
            "rooms": rooms,
            "nights": nights,
            "nightly_cost_npr": round(
                nightly_cost,
                2,
            ),
            "total_cost_npr": round(
                total_cost,
                2,
            ),
        }


    # ========================================================
    # SINGLE ACCOMMODATION RESULT
    # ========================================================

    def build_accommodation_result(
        self,
        recommendation,
        travelers,
        nights,
        enforce_inventory=True,
    ):
        """
        Convert one AccommodationKNN result into the
        service-layer structure used by the rest of SmartTrip AI.
        """

        if not isinstance(
            recommendation,
            dict,
        ):
            recommendation = dict(
                recommendation
            )

        # ----------------------------------------------------
        # Actual room price
        # ----------------------------------------------------

        price = (
            recommendation.get(
                "actual_price_npr"
            )
            or recommendation.get(
                "price_npr"
            )
        )

        price = self._safe_float(
            price,
            default=None,
        )

        if price is None or price <= 0:
            return None

        # ----------------------------------------------------
        # Room capacity
        # ----------------------------------------------------

        capacity = self._safe_int(
            recommendation.get(
                "capacity"
            ),
            default=0,
        )

        if capacity <= 0:
            return None

        # ----------------------------------------------------
        # Required rooms
        # ----------------------------------------------------

        required_rooms = (
            self.calculate_required_rooms(
                travelers=travelers,
                room_capacity=capacity,
            )
        )

        # ----------------------------------------------------
        # Actual inventory
        # ----------------------------------------------------

        available_rooms = (
            self.calculate_available_rooms(
                recommendation
            )
        )

        # ----------------------------------------------------
        # Do not claim inventory that the dataset
        # does not support.
        # ----------------------------------------------------

        if (
            enforce_inventory
            and available_rooms > 0
            and required_rooms > available_rooms
        ):
            return None

        # ----------------------------------------------------
        # Cost
        # ----------------------------------------------------

        cost = self.calculate_room_cost(
            price_per_night=price,
            rooms=required_rooms,
            nights=nights,
        )

        # ----------------------------------------------------
        # Final service object
        # ----------------------------------------------------

        hotel_lat = self._safe_float(
            recommendation.get("latitude"),
            default=None,
        )
        hotel_lon = self._safe_float(
            recommendation.get("longitude"),
            default=None,
        )
        if hotel_lat == 0 and hotel_lon == 0:
            hotel_lat, hotel_lon = None, None

        result = {
            "hotel_id": self._clean_text(
                recommendation.get(
                    "hotel_id"
                )
            ),

            "hotel_name": self._clean_text(
                recommendation.get(
                    "hotel_name"
                )
            ),

            "hotel_url": self._clean_text(
                recommendation.get(
                    "hotel_url"
                )
            ),

            "image_urls": recommendation.get("image_urls", []),

            "city": self._clean_text(
                recommendation.get(
                    "city"
                )
            ),

            "address": self._clean_text(
                recommendation.get(
                    "address"
                )
            ),

            "latitude": hotel_lat,

            "longitude": hotel_lon,

            "room_id": self._clean_text(
                recommendation.get(
                    "room_id"
                )
            ),

            "room_name": self._clean_text(
                recommendation.get(
                    "room_name"
                )
            ),

            "bed_type": self._clean_text(
                recommendation.get(
                    "bed_type"
                )
            ),

            "view": self._clean_text(
                recommendation.get(
                    "view"
                )
            ),

            "capacity_per_room": capacity,

            "travelers": travelers,

            "rooms": required_rooms,

            "available_rooms": (
                available_rooms
            ),

            "nights": nights,

            "price_per_night_npr": cost[
                "price_per_night_npr"
            ],

            "nightly_cost_npr": cost[
                "nightly_cost_npr"
            ],

            "total_cost_npr": cost[
                "total_cost_npr"
            ],

            "currency": self._clean_text(
                recommendation.get(
                    "currency"
                )
            ) or "NPR",

            "price_period": self._clean_text(
                recommendation.get(
                    "price_period"
                )
            ) or "per night",

            "tax_status": self._clean_text(
                recommendation.get(
                    "tax_status"
                )
            ),

            "availability": self._clean_text(
                recommendation.get(
                    "availability"
                )
            ),

            "quantity": self._safe_int(
                recommendation.get(
                    "quantity"
                ),
                default=0,
            ),

            "distance_km": self._safe_float(
                recommendation.get(
                    "distance_km"
                ),
                default=None,
            ),

            "star_rating": self._safe_float(
                recommendation.get(
                    "star_rating"
                ),
                default=None,
            ),

            "review_rating": self._safe_float(
                recommendation.get(
                    "review_rating"
                ),
                default=None,
            ),

            "review_count": self._safe_int(
                recommendation.get(
                    "review_count"
                ),
                default=0,
            ),

            "final_score": self._safe_float(
                recommendation.get(
                    "final_score"
                ),
                default=None,
            ),

            "destination_score": self._safe_float(
                recommendation.get(
                    "destination_score"
                ),
                default=None,
            ),

            "location_score": self._safe_float(
                recommendation.get(
                    "location_score"
                ),
                default=None,
            ),

            "capacity_score": self._safe_float(
                recommendation.get(
                    "capacity_score"
                ),
                default=None,
            ),

            "price_score": self._safe_float(
                recommendation.get(
                    "price_score"
                ),
                default=None,
            ),

            "knn_similarity": self._safe_float(
                recommendation.get(
                    "knn_similarity"
                ),
                default=None,
            ),

            "price_source": (
                self._clean_text(
                    recommendation.get(
                        "price_source"
                    )
                )
                or "Yatra For Fun"
            ),

            "scraped_at": self._clean_text(
                recommendation.get(
                    "scraped_at"
                )
            ),

            "amenities": recommendation.get(
                "amenities",
                [],
            ),
        }

        return result


    # ========================================================
    # RECOMMEND ACCOMMODATION
    # ========================================================

    def recommend(
        self,
        destination,
        travelers,
        nights,
        latitude=None,
        longitude=None,
        max_price_npr=None,
        top_k=10,
        max_distance_km=30,
        preferred_star_rating=None,
    ):
        """
        Main accommodation recommendation method.

        Parameters
        ----------
        destination:
            User-selected destination/city.

        travelers:
            Number of travelers.

        nights:
            Number of hotel nights.

        latitude / longitude:
            User/destination coordinates.

        max_price_npr:
            Maximum acceptable room price per night.

        top_k:
            Number of accommodation recommendations.

        max_distance_km:
            Maximum geographic search distance.

        preferred_star_rating:
            Optional preferred hotel star rating.
        """

        # ----------------------------------------------------
        # Validate input
        # ----------------------------------------------------

        travelers = self._safe_int(
            travelers,
            default=0,
        )

        nights = self._safe_int(
            nights,
            default=0,
        )

        if travelers <= 0:
            raise ValueError(
                "travelers must be greater than 0."
            )

        if nights <= 0:
            raise ValueError(
                "nights must be greater than 0."
            )

        if not destination:
            raise ValueError(
                "destination is required."
            )

        # ----------------------------------------------------
        # Call AccommodationKNN
        # ----------------------------------------------------

        recommendations = self.model.recommend(
            destination=destination,
            latitude=latitude,
            longitude=longitude,
            travelers=travelers,
            max_price_npr=max_price_npr,
            top_k=top_k,
            max_distance_km=max_distance_km,
            preferred_star_rating=(
                preferred_star_rating
            ),
        )

        # ----------------------------------------------------
        # Normalize result
        # ----------------------------------------------------

        if recommendations is None:
            recommendations = []

        if isinstance(
            recommendations,
            pd.DataFrame,
        ):
            recommendations = (
                recommendations
                .to_dict(
                    orient="records"
                )
            )

        # ----------------------------------------------------
        # Build service results
        # ----------------------------------------------------

        results = []

        for recommendation in recommendations:

            result = (
                self.build_accommodation_result(
                    recommendation=recommendation,
                    travelers=travelers,
                    nights=nights,
                    enforce_inventory=True,
                )
            )

            if result is not None:
                results.append(result)

        if not results:
            for recommendation in recommendations:
                result = self.build_accommodation_result(
                    recommendation=recommendation,
                    travelers=travelers,
                    nights=nights,
                    enforce_inventory=False,
                )
                if result is not None:
                    results.append(result)

        # ----------------------------------------------------
        # Re-rank after room requirement calculation
        # ----------------------------------------------------

        results.sort(
            key=lambda item: (
                -(
                    item.get(
                        "final_score"
                    )
                    or 0
                ),
                item.get(
                    "total_cost_npr",
                    float("inf"),
                ),
            )
        )

        return results


    # ========================================================
    # CHEAPEST VALID OPTION
    # ========================================================

    def recommend_cheapest(
        self,
        destination,
        travelers,
        nights,
        latitude=None,
        longitude=None,
        max_price_npr=None,
        max_distance_km=30,
    ):
        """
        Return the cheapest valid accommodation among
        KNN-generated recommendations.

        This is useful for the budget optimizer.
        """

        results = self.recommend(
            destination=destination,
            travelers=travelers,
            nights=nights,
            latitude=latitude,
            longitude=longitude,
            max_price_npr=max_price_npr,
            top_k=20,
            max_distance_km=max_distance_km,
        )

        if not results:
            return None

        return min(
            results,
            key=lambda item: item[
                "total_cost_npr"
            ],
        )


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 90)
    print(
        "SMARTTRIP AI - ACCOMMODATION SERVICE TEST"
    )
    print("=" * 90)

    service = AccommodationService()

    results = service.recommend(
        destination="Kathmandu",
        latitude=27.7172,
        longitude=85.3240,
        travelers=2,
        nights=2,
        max_price_npr=6000,
        top_k=10,
        max_distance_km=30,
    )

    print()
    print("USER REQUEST")
    print("-" * 90)
    print("Destination : Kathmandu")
    print("Travelers   : 2")
    print("Nights      : 2")
    print("Max budget  : NPR 6,000/night")

    print()
    print("ACCOMMODATION RESULTS")
    print("-" * 90)

    if not results:

        print(
            "No valid accommodation found."
        )

    else:

        for index, item in enumerate(
            results,
            start=1,
        ):

            print()
            print(
                f"{index}. "
                f"{item['hotel_name']}"
            )

            print(
                f"   Room          : "
                f"{item['room_name']}"
            )

            print(
                f"   Capacity      : "
                f"{item['capacity_per_room']}"
            )

            print(
                f"   Travelers     : "
                f"{item['travelers']}"
            )

            print(
                f"   Rooms         : "
                f"{item['rooms']}"
            )

            print(
                f"   Price/night   : "
                f"NPR "
                f"{item['price_per_night_npr']:,.2f}"
            )

            print(
                f"   Nights        : "
                f"{item['nights']}"
            )

            print(
                f"   Total         : "
                f"NPR "
                f"{item['total_cost_npr']:,.2f}"
            )

            print(
                f"   Distance      : "
                f"{item['distance_km']}"
            )

            print(
                f"   Final score   : "
                f"{item['final_score']}"
            )

            print(
                f"   Price source  : "
                f"{item['price_source']}"
            )

    print()
    print("=" * 90)
    print("ACCOMMODATION SERVICE TEST COMPLETE")
    print("=" * 90)
