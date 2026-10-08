from services.itinerary_service import ItineraryService


service = ItineraryService()

result = service.generate_full_itinerary(
    origin="Kathmandu",
    destination="Pokhara",
    interests=[
        "nature",
        "adventure",
        "culture",
    ],
    season="autumn",
    number_of_days=3,
    travelers=2,
    budget=30000,
    user_latitude=28.2096,
    user_longitude=83.9856,
    rooms=1,
    hotel_max_price_per_night=6000,
    max_distance_km=50,
    preferred_duration_hours=2,
    top_k=20,
    fare_type="normal",
)

print("=" * 90)
print("FULL SMARTTRIP ITINERARY TEST")
print("=" * 90)

# ==========================================================
# TRANSPORT
# ==========================================================

print("\nTRANSPORT")

transport = result["transportation"]

print(
    f"{transport['origin']} -> "
    f"{transport['destination']}"
)

print(
    f"Fare per person: "
    f"NPR {transport['total_fare_npr']:,.2f}"
)

print(
    f"Travelers: "
    f"{result['input']['travelers']}"
)

transport_total = (
    transport["total_fare_npr"]
    * result["input"]["travelers"]
)

print(
    f"Total transport: "
    f"NPR {transport_total:,.2f}"
)

# ==========================================================
# ACCOMMODATION
# ==========================================================

print("\nACCOMMODATION")

hotel = result["accommodation"]

print(
    f"Hotel: "
    f"{hotel.get('hotel_name')}"
)

print(
    f"Room: "
    f"{hotel.get('room_name')}"
)

print(
    f"Price per night: "
    f"NPR {hotel.get('price_per_night_npr', 0):,.2f}"
)

print(
    f"Nights: "
    f"{hotel.get('nights', 0)}"
)

print(
    f"Total: "
    f"NPR {hotel.get('total_cost_npr', 0):,.2f}"
)

# ==========================================================
# ACTIVITIES
# ==========================================================

print("\nACTIVITIES")

final_itinerary = result["final_itinerary"]

days = final_itinerary.get("days", [])

for day in days:

    print(f"\nDay {day.get('day')}")

    # IMPORTANT:
    # The itinerary uses "items", not "activities"
    items = day.get("items", [])

    for item in items:

        print(
            f"  - {item.get('attraction_name')}"
        )

        print(
            f"    Category: "
            f"{item.get('category')}"
        )

        print(
            f"    Time: "
            f"{item.get('start_time')} - "
            f"{item.get('end_time')}"
        )

        print(
            f"    Score: "
            f"{item.get('recommendation_score')}"
        )

# ==========================================================
# ITINERARY SUMMARY
# ==========================================================

print("\nITINERARY SUMMARY")

print(
    f"Total attractions: "
    f"{final_itinerary.get('total_attractions', 0)}"
)

print(
    f"Total distance: "
    f"{final_itinerary.get('total_distance_km', 0):,.2f} km"
)

print(
    f"Total travel time: "
    f"{final_itinerary.get('total_travel_time_hours', 0):,.2f} hours"
)

print(
    f"Total visit time: "
    f"{final_itinerary.get('total_visit_time_hours', 0):,.2f} hours"
)

# ==========================================================
# BUDGET
# ==========================================================

print("\nBUDGET")

budget = result["budget_optimization"]

optimized_budget = budget.get(
    "optimized_budget",
    {}
)

print(
    f"Accommodation: "
    f"NPR {optimized_budget.get('accommodation', 0):,.2f}"
)

print(
    f"Food: "
    f"NPR {optimized_budget.get('food', 0):,.2f}"
)

print(
    f"Transport: "
    f"NPR {optimized_budget.get('transport', 0):,.2f}"
)

print(
    f"Attractions: "
    f"NPR {optimized_budget.get('attractions', 0):,.2f}"
)

print(
    f"Miscellaneous: "
    f"NPR {optimized_budget.get('miscellaneous', 0):,.2f}"
)

print("-" * 50)

print(
    f"TOTAL: "
    f"NPR {optimized_budget.get('total', 0):,.2f}"
)

print(
    f"USER BUDGET: "
    f"NPR {result['final_itinerary']['budget_npr']:,.2f}"
)

print(
    f"REMAINING: "
    f"NPR {budget.get('remaining_budget', 0):,.2f}"
)

# ==========================================================
# SOURCES
# ==========================================================

print("\nDATA SOURCES")

sources = result.get("sources", {})

for key, source in sources.items():

    print(
        f"{key}: {source}"
    )

print("=" * 90)
print("TEST COMPLETE")
print("=" * 90)