# This test file checks the daily scheduling rules in GreedyScheduler and ItineraryGA.
# It ensures attractions fit between 9 AM and 6 PM, respect the 1 PM - 2 PM lunch break, avoid duplicates, and minimize travel distance.
import unittest
import copy
from datetime import datetime

from models.optimization.greedy_scheduler import GreedyScheduler
from models.optimization.itinerary_ga import ItineraryGA


# Helper function that builds a test attraction dictionary with slightly shifted GPS coordinates and score.
def attraction(index, duration=0.5):
    return {
        "attraction_id": f"a{index}",
        "attraction_name": f"Attraction {index}",
        "visit_duration_hours": duration,
        "latitude": 28.2 + index * 0.001,
        "longitude": 83.98 + index * 0.001,
        "final_score": 1.0 - index * 0.01,
    }


# Test suite verifying hard time-window, capacity, travel-time, and Genetic Algorithm schedule constraints.
class SchedulerConstraintTests(unittest.TestCase):
    # Shared helper assertion checking that a 3-day schedule obeys max 6 stops/day, 9 AM - 6 PM hours, lunch break, and no overlaps.
    def assert_valid(self, itinerary):
        days = itinerary["days"]
        self.assertEqual(len(days), 3)
        for day in days:
            items = day["items"]
            self.assertLessEqual(len(items), 6)
            previous_end = None
            for item in items:
                start = datetime.strptime(item["start_time"], "%I:%M %p")
                end = datetime.strptime(item["end_time"], "%I:%M %p")
                start_hour = start.hour + start.minute / 60
                end_hour = end.hour + end.minute / 60
                self.assertLess(start, end)
                self.assertGreaterEqual(start_hour, 9)
                self.assertLessEqual(end_hour, 18)
                self.assertTrue(end_hour <= 13 or start_hour >= 14)
                self.assertTrue(previous_end is None or start_hour >= previous_end)
                previous_end = end_hour

    # Checks that 16 short attractions fit cleanly across 3 days and remain valid after ItineraryGA optimization.
    def test_16_attractions_fit_three_days_and_survive_ga(self):
        scheduler = GreedyScheduler(max_attractions_per_day=6)
        baseline = scheduler.schedule(
            [attraction(i) for i in range(16)],
            number_of_days=3,
            start_latitude=28.2,
            start_longitude=83.98,
        )
        result = ItineraryGA(
            population_size=4,
            generations=1,
            elite_size=1,
            random_seed=42,
        ).optimize(baseline)

        self.assertTrue(result["optimized"])
        days = result["itinerary"]["days"]
        self.assertEqual(len(days), 3)
        items = [item for day in days for item in day["items"]]
        self.assertEqual(len(items), 16)
        self.assertEqual(len({item["attraction_id"] for item in items}), 16)
        self.assertTrue(all(len(day["items"]) <= 6 for day in days))
        self.assert_valid({"days": days})

    # Checks that 6 long (3.5-hour) attractions are balanced evenly as 2 per day across 3 days.
    def test_six_long_visits_are_distributed_in_pairs(self):
        scheduler = GreedyScheduler()
        result = scheduler.schedule(
            [attraction(i, duration=3.5) for i in range(6)],
            number_of_days=3,
        )
        self.assertEqual([len(day["items"]) for day in result["days"]], [2, 2, 2])
        self.assertEqual(result["total_attractions"], 6)
        self.assert_valid(result)

    # Checks that grouping nearby attractions together produces less total travel time than spread-out locations.
    def test_geographic_clusters_reduce_total_travel(self):
        scheduler = GreedyScheduler()
        clustered = [
            attraction(i, 0.75)
            | {"latitude": 28.2 + (i // 3) * 0.005 + (i % 3) * 0.0002,
               "longitude": 83.98 + (i // 3) * 0.005 + (i % 3) * 0.0002}
            for i in range(6)
        ]
        spread = [
            attraction(i, 0.75)
            | {"latitude": 28.2 + i * 0.05, "longitude": 83.98 + i * 0.05}
            for i in range(6)
        ]
        clustered_result = scheduler.schedule(clustered, 3)
        spread_result = scheduler.schedule(spread, 3)
        self.assertLess(
            clustered_result["total_travel_time_hours"],
            spread_result["total_travel_time_hours"],
        )

    # Checks that travel time between distant stops is included in the daily schedule math.
    def test_travel_time_is_counted_when_assigning_candidates(self):
        scheduler = GreedyScheduler()
        candidates = [
            attraction(i, 1.5)
            | {"latitude": 28.2 + i * 0.08, "longitude": 83.98 + i * 0.08}
            for i in range(6)
        ]
        result = scheduler.schedule(candidates, 3, 28.2, 83.98)
        self.assertEqual(result["total_attractions"], 6)
        self.assertGreater(result["total_travel_time_hours"], 0.6)
        self.assert_valid(result)

    # Checks that an attraction hundreds of kilometers away that cannot be reached and visited in one day raises ValueError.
    def test_single_attraction_outside_travel_window_is_infeasible(self):
        scheduler = GreedyScheduler()
        remote = attraction(0, 4.0) | {"latitude": 35.0, "longitude": 90.0}
        with self.assertRaisesRegex(ValueError, "Scheduling infeasible"):
            scheduler.schedule([remote], 3, 28.2, 83.98)

    # Checks that passing more attractions than (days * max_attractions_per_day) raises an explicit capacity error.
    def test_capacity_overflow_is_explicit(self):
        scheduler = GreedyScheduler(max_attractions_per_day=6)
        with self.assertRaisesRegex(ValueError, "Maximum capacity is 18"):
            scheduler.schedule(
                [attraction(i) for i in range(20)],
                number_of_days=3,
            )

    # Checks that an empty candidate list returns success=False and 0 days raises ValueError.
    def test_empty_and_invalid_duration_are_handled(self):
        scheduler = GreedyScheduler()
        self.assertFalse(scheduler.schedule([], number_of_days=3)["success"])
        with self.assertRaisesRegex(ValueError, "number_of_days"):
            scheduler.schedule([], number_of_days=0)

    # Checks that duplicate attraction IDs in the input list are automatically deduplicated while preserving order.
    def test_duplicate_ids_are_removed_deterministically(self):
        scheduler = GreedyScheduler()
        result = scheduler.schedule(
            [attraction(1), attraction(1), attraction(2)],
            number_of_days=1,
        )
        items = result["days"][0]["items"]
        self.assertEqual([item["attraction_id"] for item in items], ["a1", "a2"])

    # Checks that two 4-hour attractions on a single day are rejected rather than pushing past 6 PM.
    def test_infeasible_activities_are_rejected_instead_of_extending_day(self):
        scheduler = GreedyScheduler(max_attractions_per_day=6)
        with self.assertRaisesRegex(ValueError, "Scheduling infeasible"):
            scheduler.schedule(
                [attraction(i, duration=4.0) for i in range(2)],
                number_of_days=1,
            )

    # Checks that ItineraryGA keeps the valid baseline itinerary intact even when random mutations would break constraints.
    def test_ga_preserves_valid_baseline_when_mutation_is_infeasible(self):
        scheduler = GreedyScheduler()
        baseline = scheduler.schedule(
            [attraction(i, 3.5) for i in range(6)],
            number_of_days=3,
        )
        before = [[item["attraction_id"] for item in day["items"]] for day in baseline["days"]]
        ga = ItineraryGA(population_size=8, generations=2, elite_size=2, random_seed=42)
        result = ga.optimize(baseline)
        self.assertTrue(result["optimized"])
        optimized = result["itinerary"]
        after_ids = [item["attraction_id"] for day in optimized["days"] for item in day["items"]]
        self.assertEqual(sorted(after_ids), sorted(item for day in before for item in day))
        self.assertEqual(len(optimized["days"]), 3)
        self.assertTrue(all(len(day["items"]) <= 6 for day in optimized["days"]))

    # Checks that 1.25-hour stops cleanly schedule around the 1 PM - 2 PM lunch window and finish by 6 PM.
    def test_lunch_and_end_of_day_are_hard_limits(self):
        scheduler = GreedyScheduler()
        result = scheduler.schedule(
            [attraction(i, duration=1.25) for i in range(6)],
            number_of_days=3,
        )
        self.assert_valid(result)

    # Checks that ItineraryGA's final safety validator catches wrong day counts, dropped items, duplicates, overlaps, and late finishes.
    def test_final_validator_rejects_four_days_dropped_duplicates_overlaps_and_late_items(self):
        scheduler = GreedyScheduler()
        baseline = scheduler.schedule(
            [attraction(i, duration=0.5) for i in range(6)],
            number_of_days=3,
        )
        ga = ItineraryGA(population_size=4, generations=1, elite_size=1)
        expected_ids = {item["attraction_id"] for day in baseline["days"] for item in day["items"]}

        # Tamper with day count and confirm validator rejects it.
        four_day = copy.deepcopy(baseline)
        four_day["days"].append({"day": 4, "items": []})
        with self.assertRaisesRegex(RuntimeError, "changed the requested duration"):
            ga._validate_final_schedule(four_day, 3, 6, expected_ids)

        # Remove an attraction and confirm validator catches the missing item.
        dropped = copy.deepcopy(baseline)
        dropped["days"][0]["items"].pop()
        with self.assertRaisesRegex(RuntimeError, "scheduled 5 attractions"):
            ga._validate_final_schedule(dropped, 3, 6, expected_ids)

        # Duplicate an attraction and confirm validator catches the duplicate ID.
        duplicate = copy.deepcopy(baseline)
        day_with_two = next(day for day in duplicate["days"] if len(day["items"]) >= 2)
        day_with_two["items"].append(copy.deepcopy(day_with_two["items"][0]))
        with self.assertRaisesRegex(RuntimeError, "duplicate attraction"):
            ga._validate_final_schedule(duplicate, 3, 7, expected_ids)

        # Force two stops to have the same start time and confirm validator catches the time overlap.
        overlap = copy.deepcopy(baseline)
        day_with_two = next(day for day in overlap["days"] if len(day["items"]) >= 2)
        day_with_two["items"][1]["start_time"] = day_with_two["items"][0]["start_time"]
        with self.assertRaisesRegex(RuntimeError, "overlap"):
            ga._validate_final_schedule(overlap, 3, 6, expected_ids)

        # Push an end time to 6:01 PM and confirm validator rejects activities past 6:00 PM.
        late = copy.deepcopy(baseline)
        late["days"][0]["items"][-1]["end_time"] = "6:01 PM"
        with self.assertRaisesRegex(RuntimeError, "falls outside"):
            ga._validate_final_schedule(late, 3, 6, expected_ids)


if __name__ == "__main__":
    unittest.main()
