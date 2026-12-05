# Accommodation service for Smart Trip AI that finds and prices hotel rooms for a trip.
# Uses the KNN hotel recommendation model, calculates required room counts, and computes total stay costs in NPR.

import os
import sys
import math
import pandas as pd


# Add the parent ai_agent folder to Python's import path so local models load cleanly
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
AI_AGENT_DIR = os.path.abspath(
    os.path.join(CURRENT_DIR, "..")
)

if AI_AGENT_DIR not in sys.path:
    sys.path.insert(0, AI_AGENT_DIR)


from models.recommendation.accommodation_knn import AccommodationKNN


# Main service class that wraps the KNN hotel model with room sizing, inventory checks, and cost math
class AccommodationService:

    # Initialize the service and load the trained KNN accommodation recommender
    def __init__(self):

        self.model = AccommodationKNN()


    # Safely convert an input value into a non-negative integer, returning default when invalid
    @staticmethod
    def _safe_int(value, default=0):
        try:
            value = int(value)

            if value < 0:
                return default

            return value

        except (TypeError, ValueError):
            return default


    # Safely convert an input value into a finite float, returning default for NaN, infinity, or bad text
    @staticmethod
    def _safe_float(value, default=None):
        try:
            value = float(value)

            if not math.isfinite(value):
                return default

            return value

        except (TypeError, ValueError):
            return default


    # Convert text fields cleanly to stripped strings while turning None or pandas NaN into empty text
    @staticmethod
    def _clean_text(value):
        if value is None:
            return ""

        if pd.isna(value):
            return ""

        return str(value).strip()


    # Calculate how many hotel rooms are needed for the group based on travelers and guests per room
    def calculate_required_rooms(
        self,
        travelers,
        room_capacity,
    ):

        # Clean and validate both traveler count and single-room guest capacity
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

        # Round up so every traveler gets a bed
        return math.ceil(
            travelers / room_capacity
        )


    # Check how many rooms of this type are currently active and available to book
    def calculate_available_rooms(
        self,
        room,
    ):

        quantity = self._safe_int(
            room.get("quantity"),
            default=0,
        )

        availability = self._clean_text(
            room.get("availability")
        ).lower()

        # Inactive listings or zero-stock rooms return 0 available units
        if availability == "inactive":
            return 0

        if quantity <= 0:
            return 0

        return quantity


    # Compute the nightly and total NPR stay cost from nightly room price, room count, and nights
    def calculate_room_cost(
        self,
        price_per_night,
        rooms,
        nights,
    ):

        # Validate nightly room price, room count, and number of nights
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

        # Multiply nightly rate by rooms, then multiply by total nights stayed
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


    # Turn one raw KNN hotel row into a clean dictionary with room counts, coordinates, scores, and total price
    def build_accommodation_result(
        self,
        recommendation,
        travelers,
        nights,
        enforce_inventory=True,
    ):

        if not isinstance(
            recommendation,
            dict,
        ):
            recommendation = dict(
                recommendation
            )


        # Step 1: Read and validate the nightly room rate in NPR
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


        # Step 2: Check room guest capacity and skip invalid zero-capacity rows
        capacity = self._safe_int(
            recommendation.get(
                "capacity"
            ),
            default=0,
        )

        if capacity <= 0:
            return None


        # Step 3: Compute rooms needed and compare against available hotel room inventory
        required_rooms = (
            self.calculate_required_rooms(
                travelers=travelers,
                room_capacity=capacity,
            )
        )


        available_rooms = (
            self.calculate_available_rooms(
                recommendation
            )
        )


        if (
            enforce_inventory
            and available_rooms > 0
            and required_rooms > available_rooms
        ):
            return None


        # Step 4: Calculate nightly and full-stay costs in NPR
        cost = self.calculate_room_cost(
            price_per_night=price,
            rooms=required_rooms,
            nights=nights,
        )


        # Step 5: Clean hotel GPS coordinates and ignore placeholder (0, 0) coordinates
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

        # Step 6: Assemble the structured hotel recommendation dictionary for downstream services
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


    # Recommend ranked hotel options for a destination, traveler group, nightly budget, and stay length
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


        # Step 1: Validate required trip inputs before querying the KNN model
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


        # Step 2: Query the KNN accommodation model for matching candidate rooms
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


        # Normalize DataFrame or None outputs into a plain list of dictionaries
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


        # Step 3: Build priced room results while strictly checking room stock first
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

        # Fallback: If strict stock filtering removed every hotel, relax room stock enforcement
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


        # Step 4: Sort candidates by highest recommendation score first, then lowest total cost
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


    # Convenience helper that returns the single lowest-cost valid hotel option for the stay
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


# Manual command-line smoke test to preview Kathmandu hotel recommendations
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
