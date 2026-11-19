import unittest
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen
import json
import pandas as pd
from unittest.mock import patch

from http_service import ItineraryHandler, dispatch, generate_itinerary, get_catalog, validate_payload
from services.destination_scope import UnsupportedDestinationError


VALID = {
    "origin": "Kathmandu",
    "destination": "Pokhara",
    "interests": ["nature", "culture"],
    "season": "autumn",
    "number_of_days": 3,
    "travelers": 2,
    "budget": 30000,
    "user_latitude": 28.2096,
    "user_longitude": 83.9856,
}


class FakeItineraryService:
    def generate_full_itinerary(self, **kwargs):
        self.kwargs = kwargs
        return {
            "input": kwargs,
            "final_itinerary": {"days": []},
            "budget_optimization": {
                "baseline_budget": {"total": 10},
                "optimized_budget": {"total": 10},
                "budget_semantics": {"optimized_is_actual_spending": False},
                "price_sources": {
                    "attraction_fee_status": "unknown",
                    "unpriced_attraction_ids": ["a1"],
                },
            },
            "scalar": __import__("numpy").int64(2),
        }


class FakeRanker:
    def __init__(self, resolves=True):
        self.districts = pd.DataFrame([
            {"district_id": "D007", "district_name": "Ilam"},
        ])
        self.resolves = resolves

    def get_requested_destination(self, destination):
        if not self.resolves:
            return None
        return {"district_id": "D007", "name": destination}


class HttpServiceTests(unittest.TestCase):
    def test_catalog_includes_every_data_family_needed_by_backend_sync(self):
        catalog = get_catalog()
        expected = {
            "districts", "destinations", "attractions", "activities", "food",
            "experiences", "seasonality", "transportation", "accommodations", "rooms",
        }
        self.assertEqual(set(catalog), expected)
        id_fields = {
            "districts": "district_id", "destinations": "destination_id",
            "attractions": "attraction_id", "activities": "activity_id",
            "food": "food_id", "experiences": "experience_id",
            "seasonality": "seasonality_id", "transportation": "dotm_route_id",
            "accommodations": "hotel_id", "rooms": "room_id",
        }
        for collection, id_field in id_fields.items():
            self.assertTrue(catalog[collection], collection)
            self.assertTrue(all(item.get(id_field) is not None for item in catalog[collection]), collection)

    def test_health(self):
        status, response = dispatch("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "ok")

    def test_default_candidate_count_scales_to_trip_length(self):
        self.assertEqual(validate_payload(VALID)["top_k"], 12)
        self.assertEqual(validate_payload({**VALID, "number_of_days": 7})["top_k"], 21)

    def test_health_reports_missing_runtime_packages(self):
        with patch("http_service.missing_runtime_dependencies", return_value=["pandas"]):
            status, response = dispatch("GET", "/health")
        self.assertEqual(status, 503)
        self.assertEqual(response["missing_dependencies"], ["pandas"])
        self.assertIn(".venv", response["install_command"])

    def test_server_startup_fails_fast_with_virtualenv_instructions(self):
        with patch("http_service.missing_runtime_dependencies", return_value=["pandas"]):
            with self.assertRaisesRegex(SystemExit, "\\.venv.*requirements.txt"):
                import http_service
                http_service.main()

    def test_health_http_endpoint(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), ItineraryHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{server.server_port}/health") as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.load(response)["service"], "smarttrip-itinerary")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_destination_validator_accepts_a_place_in_trained_district_data(self):
        status, response = dispatch(
            "POST", "/validate-destination", {"destination": "Sandakpur"},
            ranker_factory=FakeRanker,
        )
        self.assertEqual(status, 200)
        self.assertEqual(response["district_id"], "D007")
        self.assertTrue(response["supported"])

    def test_destination_validator_returns_a_specific_out_of_scope_error(self):
        status, response = dispatch(
            "POST", "/validate-destination", {"destination": "Paris"},
            ranker_factory=lambda: FakeRanker(resolves=False),
        )
        self.assertEqual(status, 422)
        self.assertIn("outside SmartTrip's seven trained districts", response["error"])


    def test_request_maps_to_existing_itinerary_service(self):
        fake = FakeItineraryService()
        result = generate_itinerary(
            {**VALID, "rooms": 1, "fare_type": "deluxe"},
            service_factory=lambda: fake,
        )
        self.assertEqual(fake.kwargs["number_of_days"], 3)
        self.assertEqual(fake.kwargs["user_latitude"], 28.2096)
        self.assertEqual(fake.kwargs["fare_type"], "deluxe")
        self.assertEqual(result["scalar"], 2)
        self.assertEqual(result["budget_optimization"]["price_sources"]["attraction_fee_status"], "unknown")

    def test_invalid_request_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_payload({**VALID, "travelers": 0})
        status, response = dispatch("POST", "/generate-itinerary", {**VALID, "interests": []})
        self.assertEqual(status, 422)
        self.assertIn("interests", response["error"])

    def test_pipeline_feasibility_errors_are_controlled(self):
        class InfeasibleService:
            def generate_full_itinerary(self, **kwargs):
                raise RuntimeError("No official DoTM transportation route found.")

        status, response = dispatch(
            "POST", "/generate-itinerary", VALID,
            service_factory=InfeasibleService,
        )
        self.assertEqual(status, 422)
        self.assertIn("transportation route is unavailable", response["error"])

    def test_out_of_scope_generation_error_stays_specific(self):
        class UnsupportedService:
            def generate_full_itinerary(self, **kwargs):
                raise UnsupportedDestinationError(
                    "Requested destination is outside SmartTrip's seven trained districts or destination data."
                )

        status, response = dispatch("POST", "/generate-itinerary", VALID, service_factory=UnsupportedService)
        self.assertEqual(status, 422)
        self.assertIn("outside SmartTrip's seven trained districts", response["error"])

    def test_budget_semantics_and_unknown_prices_are_preserved(self):
        result = generate_itinerary(VALID, service_factory=FakeItineraryService)
        budget = result["budget_optimization"]
        self.assertFalse(budget["budget_semantics"]["optimized_is_actual_spending"])
        self.assertEqual(budget["price_sources"]["attraction_fee_status"], "unknown")
        self.assertEqual(budget["price_sources"]["unpriced_attraction_ids"], ["a1"])

    def test_real_ranker_resolves_annapurna_base_camp_and_boundary_places(self):
        for place, expected_district in (
            ("Annapurna Base Camp", "d001"),
            ("ABC", "d001"),
            ("Mardi Himal", "d001"),
            ("Ghandruk", "d001"),
            ("Kapuche Lake", "d001"),
            ("Sundarijal", "d002"),
            ("Madi Valley", "d003"),
            ("Phulchoki", "d004"),
            ("Ranikot", "d005"),
            ("Dhumba Lake", "d006"),
            ("Pashupatinagar", "d007"),
            ("baldhunga", "d007"),
            ("Bhaludhunga", "d007"),
            ("baldhunga in illam", "d007"),
        ):
            status, response = dispatch("POST", "/validate-destination", {"destination": place})
            self.assertEqual(status, 200, place)
            self.assertTrue(response["supported"], place)
            self.assertEqual(response["district_id"].lower(), expected_district, place)
            self.assertIn("latitude", response)
            self.assertIn("longitude", response)

        # Even if stale/bogus Kathmandu coordinates are passed with 'baldhunga',
        # it must snap to Ilam (d007) and never plan a Kathmandu itinerary.
        baldhunga_result = generate_itinerary({
            "origin": "Kathmandu",
            "destination": "baldhunga",
            "interests": ["nature", "adventure"],
            "season": "autumn",
            "number_of_days": 2,
            "travelers": 2,
            "budget": 35000,
            "user_latitude": 27.7172,
            "user_longitude": 85.3240,
        })
        self.assertEqual(len(baldhunga_result["final_itinerary"]["days"]), 2)
        scheduled_names = [
            item.get("attraction_name", "")
            for day in baldhunga_result["final_itinerary"]["days"]
            for item in day.get("items", [])
        ]
        self.assertTrue(len(scheduled_names) > 0)
        for name in scheduled_names:
            self.assertNotIn("Swayambhu", name)
            self.assertNotIn("Pashupatinath", name)
            self.assertNotIn("Boudhanath", name)

        # Arbitrary geolocation inside Kaski district boundary polygon
        status, boundary_resp = dispatch(
            "POST",
            "/validate-destination",
            {
                "destination": "Hidden Sanctuary Camp",
                "latitude": 28.46,
                "longitude": 83.88,
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(boundary_resp["district_id"].lower(), "d001")

    def test_annapurna_base_camp_generates_complete_itinerary_without_crashing(self):
        result = generate_itinerary({
            "origin": "Kathmandu",
            "destination": "Annapurna Base Camp",
            "interests": ["nature", "hiking", "adventure"],
            "season": "autumn",
            "number_of_days": 3,
            "travelers": 2,
            "budget": 35000,
        })
        self.assertEqual(len(result["final_itinerary"]["days"]), 3)
        self.assertGreater(result["final_itinerary"]["total_attractions"], 0)
        self.assertTrue(result["accommodation"].get("hotel_name"))
        self.assertIsNotNone(result["transportation"].get("total_fare_npr"))


if __name__ == "__main__":
    unittest.main()
