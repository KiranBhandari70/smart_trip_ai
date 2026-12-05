# This end-to-end test runs the complete SmartTrip AI itinerary pipeline from Kathmandu to Pokhara.
# It checks transport fares, hotel selection, daily attraction scheduling, travel times, lunch breaks, and budget math.
from services.itinerary_service import ItineraryService
import math
from datetime import datetime

from models.optimization.greedy_scheduler import (
    DEFAULT_END_HOUR,
    DEFAULT_LUNCH_END,
    DEFAULT_LUNCH_START,
    DEFAULT_MAX_ATTRACTIONS_PER_DAY,
    DEFAULT_MIN_TRAVEL_TIME_HOURS,
    DEFAULT_START_HOUR,
    DEFAULT_TRAVEL_SPEED_KMH,
)


# Calculates straight-line distance in kilometers between two GPS points using the Haversine formula.
def haversine_km(lat1, lon1, lat2, lon2):
    radius = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# Converts a 12-hour clock string like "2:30 PM" into decimal hours like 14.5 for easy time comparisons.
def clock_hour(value):
    parsed = datetime.strptime(value, "%I:%M %p")
    return parsed.hour + parsed.minute / 60


# Create the main itinerary service and generate a 3-day Pokhara trip for 2 travelers with a 30,000 NPR budget.
service = ItineraryService()
destination_latitude = 28.2096
destination_longitude = 83.9856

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
    user_latitude=destination_latitude,
    user_longitude=destination_longitude,
    rooms=1,
    hotel_max_price_per_night=6000,
    max_distance_km=50,
    preferred_duration_hours=2,
    top_k=16,
    fare_type="normal",
)

print("=" * 90)
print("FULL SMARTTRIP ITINERARY TEST")
print("=" * 90)


# Print transportation route details and total bus fare for all travelers.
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


# Print recommended hotel, room type, nightly rate, and total stay cost.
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


# Verify that the final itinerary has the exact number of days, unique attractions, and matching summary totals.
print("\nACTIVITIES")

final_itinerary = result["final_itinerary"]

days = final_itinerary.get("days", [])

assert len(days) == result["input"]["number_of_days"], (
    f"Expected {result['input']['number_of_days']} days, got {len(days)}"
)
all_items = [item for day in days for item in day.get("items", [])]
assert len(all_items) == final_itinerary.get("total_attractions"), (
    "Final attraction summary does not match scheduled items"
)
assert len({item.get("attraction_id") for item in all_items}) == len(all_items), (
    "Duplicate attraction IDs in final itinerary"
)
assert len(all_items) == result["activities"]["recommendation_count"], (
    "Not all selected recommendation candidates were scheduled"
)
assert sum(day.get("total_attractions", 0) for day in days) == len(all_items)
for summary_key in (
    "total_distance_km",
    "total_travel_time_hours",
    "total_visit_time_hours",
):
    per_day_total = sum(day.get(summary_key, 0) for day in days)
    assert abs(per_day_total - final_itinerary.get(summary_key, 0)) <= 0.02, (
        f"Final {summary_key} does not match the rebuilt day summaries"
    )

# Map recommended attractions by ID so we can cross-check durations and travel distances for every scheduled stop.
recommendations_by_id = {
    str(item.get("attraction_id")): item
    for item in result["activities"]["recommendations"]
}
recalculated_distance = 0.0
recalculated_travel = 0.0
recalculated_visit = 0.0
day_start_locations = []

# Walk through every day and check daily limits, 9 AM to 6 PM hours, lunch break avoidance, and travel time math.
for day in days:
    items = day.get("items", [])
    assert len(items) <= DEFAULT_MAX_ATTRACTIONS_PER_DAY, (
        f"Day {day.get('day')} exceeds configured attraction limit"
    )
    previous_end = None
    start_location = day.get("start_location", {})
    day_start_locations.append(start_location)
    previous_latitude = start_location.get("latitude")
    previous_longitude = start_location.get("longitude")
    scheduled_cursor = DEFAULT_START_HOUR

    for item in items:
        # Ensure each stop starts after the previous stop, stays within daytime hours, and never overlaps lunch.
        start = datetime.strptime(item["start_time"], "%I:%M %p")
        end = datetime.strptime(item["end_time"], "%I:%M %p")
        start_hour = clock_hour(item["start_time"])
        end_hour = clock_hour(item["end_time"])
        assert start < end, f"Invalid activity time: {item}"
        assert DEFAULT_START_HOUR <= start_hour and end_hour <= DEFAULT_END_HOUR, (
            f"Activity outside 9 AM–6 PM: {item}"
        )
        assert previous_end is None or start_hour >= previous_end, (
            f"Overlapping activities on day {day.get('day')}"
        )
        assert end_hour <= DEFAULT_LUNCH_START or start_hour >= DEFAULT_LUNCH_END, (
            f"Activity overlaps lunch on day {day.get('day')}"
        )

        # Confirm the scheduled visit duration matches the dataset's clamped duration (between 0.5 and 4.0 hours).
        recommendation = recommendations_by_id[str(item["attraction_id"])]
        source_duration = recommendation.get("visit_duration_hours")
        if source_duration is None or source_duration <= 0:
            source_duration = 0.5
        source_duration = max(0.5, min(4.0, float(source_duration)))
        visit_duration = float(item["visit_duration_hours"])
        assert abs(visit_duration - source_duration) < 0.0001, (
            f"Visit duration changed for attraction {item['attraction_id']}"
        )

        # Recalculate GPS distance and travel time from the previous stop and confirm they match the itinerary output.
        latitude = float(item["latitude"])
        longitude = float(item["longitude"])
        distance = haversine_km(
            float(previous_latitude),
            float(previous_longitude),
            latitude,
            longitude,
        )
        travel = max(distance / DEFAULT_TRAVEL_SPEED_KMH, DEFAULT_MIN_TRAVEL_TIME_HOURS)
        assert abs(float(item["distance_from_previous_km"]) - distance) <= 0.011
        assert abs(float(item["travel_time_hours"]) - travel) <= 0.011

        # Verify start and end clock times properly account for travel time and push past the 1 PM - 2 PM lunch hour if needed.
        expected_start = scheduled_cursor + travel
        if DEFAULT_LUNCH_START <= expected_start < DEFAULT_LUNCH_END:
            expected_start = DEFAULT_LUNCH_END
        if expected_start < DEFAULT_LUNCH_START and expected_start + visit_duration > DEFAULT_LUNCH_START:
            expected_start = DEFAULT_LUNCH_END
        assert abs(start_hour - expected_start) <= (1 / 60 + 0.0001), (
            f"Activity time does not include route/lunch constraints: {item}"
        )
        expected_end = expected_start + visit_duration
        assert abs(end_hour - expected_end) <= (1 / 60 + 0.0001), (
            f"Activity end does not match its source duration: {item}"
        )

        recalculated_distance += distance
        recalculated_travel += travel
        recalculated_visit += visit_duration
        previous_end = end_hour
        scheduled_cursor = end_hour
        previous_latitude = latitude
        previous_longitude = longitude

# Confirm cumulative distance, travel hours, and visit hours across all days match the top-level itinerary totals.
assert abs(recalculated_distance - final_itinerary["total_distance_km"]) <= 0.02
assert abs(recalculated_travel - final_itinerary["total_travel_time_hours"]) <= 0.02
assert abs(recalculated_visit - final_itinerary["total_visit_time_hours"]) <= 0.02

# Confirm every day starts from the destination coordinates.
for location in day_start_locations:
    assert abs(location["latitude"] - destination_latitude) < 0.0001
    assert abs(location["longitude"] - destination_longitude) < 0.0001

# Print the scheduled attractions for each day so a reader can inspect the generated plan.
for day in days:

    print(f"\nDay {day.get('day')}")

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


# Verify that budget optimization sums match, stays within the user's budget, and records real data sources.
print("\nBUDGET")

budget = result["budget_optimization"]

optimized_budget = budget.get(
    "optimized_budget",
    {}
)
budget_components = [
    optimized_budget.get(key, 0)
    for key in ("accommodation", "food", "transport", "attractions", "miscellaneous")
]
assert abs(sum(budget_components) - optimized_budget.get("total", 0)) <= 0.02, (
    "Budget allocation total does not equal its components"
)
budget_semantics = budget.get("budget_semantics", {})
assert budget_semantics.get("optimized") == "estimate_bounded_budget_allocation"
assert budget_semantics.get("optimized_is_actual_spending") is False
assert optimized_budget.get("total", 0) <= result["input"]["budget_npr"] + 0.02
assert abs(
    result["input"]["budget_npr"]
    - optimized_budget.get("total", 0)
    - budget.get("remaining_budget", 0)
) <= 0.02
baseline_budget = budget.get("baseline_budget", {})
assert abs(
    sum(baseline_budget.get(key, 0) for key in (
        "accommodation", "food", "transport", "attractions", "miscellaneous"
    ))
    - baseline_budget.get("total", 0)
) <= 0.02
price_sources = budget.get("price_sources", {})
assert price_sources.get("accommodation") == hotel.get("price_source")
assert price_sources.get("transport") == transport.get("source_type")
assert price_sources.get("food_estimate")
assert price_sources.get("miscellaneous_estimate")
assert price_sources.get("attraction_fees")
assert result["sources"]["transportation"] == transport.get("source_type")
assert result["sources"]["accommodation"] == hotel.get("price_source")
if baseline_budget.get("attractions", 0) == 0:
    assert "fees are unknown" in price_sources["attraction_fees"]
    assert price_sources.get("attraction_fee_status") == "unknown"
    assert price_sources.get("unpriced_attraction_ids"), (
        "Unknown attraction fees should identify the attractions whose "
        "prices were unavailable"
    )
assert abs(
    hotel.get("price_per_night_npr", 0) * hotel.get("rooms", 1) * hotel.get("nights", 0)
    - hotel.get("total_cost_npr", 0)
) <= 0.02, "Accommodation total does not match its selected nightly price"
assert abs(
    transport.get("total_fare_npr", 0) * result["input"]["travelers"]
    - optimized_budget.get("transport", 0)
) <= 0.02, "Transport budget does not match the DoTM fare and traveler count"

# Print baseline cost estimates, GA budget breakdown, and verified data sources.
print("Baseline estimated costs (includes configured estimates):")
for key in ("accommodation", "food", "transport", "attractions", "miscellaneous"):
    print(f"  {key}: NPR {baseline_budget.get(key, 0):,.2f}")
print(f"  estimated total: NPR {baseline_budget.get('total', 0):,.2f}")
print("GA budget allocation (not actual spending):")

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
    f"TOTAL ALLOCATED: "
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


print("\nDATA SOURCES")

sources = result.get("sources", {})

for key, source in sources.items():

    print(
        f"{key}: {source}"
    )

print("=" * 90)
print("TEST COMPLETE")
print("=" * 90)
