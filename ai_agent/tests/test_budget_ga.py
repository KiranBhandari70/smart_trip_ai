import unittest

from models.optimization.budget_ga import BudgetGA


def sample_itinerary(items=None, days=2):
    items = items or []
    return {
        "destination": "Testville",
        "days": [
            {"day": n + 1, "items": items if n == 0 else []}
            for n in range(days)
        ],
    }


class BudgetGACorrectnessTests(unittest.TestCase):
    def setUp(self):
        self.ga = BudgetGA(population_size=4, generations=1, elite_size=1)

    def test_estimate_arithmetic_and_unknown_attraction_fee(self):
        itinerary = sample_itinerary([
            {"attraction_id": "fee-unknown"},
            {"attraction_id": "priced", "entry_fee_npr": 50},
        ])
        estimate = self.ga.estimate_base_budget(
            itinerary,
            travelers=2,
            accommodation_cost_per_night=100,
            transport_cost_per_day=10,
            food_cost_per_person_per_day=20,
            miscellaneous_cost_per_person_per_day=5,
        )
        self.assertEqual(estimate["accommodation"], 100)
        self.assertEqual(estimate["transport"], 40)
        self.assertEqual(estimate["food"], 80)
        self.assertEqual(estimate["attractions"], 100)
        self.assertEqual(estimate["miscellaneous"], 20)
        self.assertEqual(estimate["total"], 340)
        self.assertEqual(estimate["attractions_cost_status"], "partial")
        self.assertEqual(estimate["unpriced_attraction_ids"], ["fee-unknown"])
        self.assertIsNone(self.ga._get_attraction_cost({"name": "unpriced"}))

    def test_selected_room_and_nights_and_transport_travelers_are_fixed(self):
        itinerary = sample_itinerary(days=3)
        baseline = self.ga.estimate_base_budget(
            itinerary,
            travelers=2,
            accommodation_result={
                "total_cost": 700,
                "rooms": 2,
                "price_source": "hotel source",
            },
            transportation_result={"total_fare_npr": 80},
            food_cost_per_person_per_day=10,
            miscellaneous_cost_per_person_per_day=0,
        )
        self.assertEqual(baseline["accommodation"], 700)
        self.assertEqual(baseline["transport"], 160)
        result = self.ga.optimize(
            itinerary,
            user_budget=5000,
            travelers=2,
            accommodation_result={
                "total_cost": 700,
                "rooms": 2,
                "price_source": "hotel source",
            },
            transportation_result={
                "total_fare_npr": 80,
                "source_type": "official fare",
            },
            food_cost_per_person_per_day=10,
            miscellaneous_cost_per_person_per_day=0,
        )
        allocated = result["itinerary"]["budget_optimization"]["optimized_budget"]
        self.assertEqual(allocated["accommodation"], 700)
        self.assertEqual(allocated["transport"], 160)

    def test_unavailable_route_fare_does_not_get_replaced_by_per_day_guess(self):
        estimate = self.ga.estimate_base_budget(
            sample_itinerary(days=7),
            travelers=2,
            transportation_result={"fare_available": False, "total_fare_npr": None},
            transport_cost_per_day=2500,
            food_cost_per_person_per_day=0,
            miscellaneous_cost_per_person_per_day=0,
        )
        self.assertEqual(estimate["transport"], 0)

    def test_under_budget_estimate_leaves_remainder_unallocated(self):
        result = self.ga.optimize(
            sample_itinerary(), user_budget=10_000, travelers=1,
            accommodation_cost_per_night=100,
            transport_cost_per_day=50,
            food_cost_per_person_per_day=100,
            miscellaneous_cost_per_person_per_day=20,
        )
        budget = result["itinerary"]["budget_optimization"]
        self.assertEqual(budget["optimized_budget"]["total"], 440)
        self.assertEqual(budget["remaining_budget_npr"], 9560)
        self.assertEqual(budget["optimized_budget"]["attractions"], 0)
        self.assertFalse(budget["budget_semantics"]["optimized_is_actual_spending"])

    def test_no_negative_allocations_and_overflow_is_capped(self):
        result = self.ga.optimize(
            sample_itinerary(), user_budget=50, travelers=1,
            accommodation_cost_per_night=100,
            transport_cost_per_day=50,
            food_cost_per_person_per_day=100,
            miscellaneous_cost_per_person_per_day=20,
        )
        budget = result["itinerary"]["budget_optimization"]["optimized_budget"]
        self.assertTrue(all(budget[key] >= 0 for key in self.ga.CATEGORIES))
        self.assertLessEqual(budget["total"], 50.01)

    def test_fixed_cost_over_user_budget_is_reported(self):
        result = self.ga.optimize(
            sample_itinerary(), user_budget=20,
            accommodation_result={
                "total_cost": 25,
                "rooms": 1,
                "price_source": "hotel source",
            },
        )
        self.assertFalse(result["optimized"])
        self.assertIn("fixed costs", result["reason"])


if __name__ == "__main__":
    unittest.main()
