# This test file checks the Python HTTP microservice that connects the AI agent to the Node.js backend.
# It tests health checks, travel catalog endpoints, destination validation across the 7 trained districts, and itinerary generation.
import unittest
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import Request, urlopen
import json
import os
import pandas as pd
from unittest.mock import patch

from http_service import ItineraryHandler, dispatch, generate_itinerary, get_catalog, resolve_bind_address, validate_payload
from services.destination_scope import UnsupportedDestinationError


# Sample valid trip request payload used across multiple HTTP endpoint tests.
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


# Mock itinerary service that records input arguments and returns a minimal result including a NumPy number for JSON serialization testing.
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


# Mock recommendation ranker used to simulate supported or unsupported destination lookups.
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


# Test suite covering every endpoint and error condition of the Python AI HTTP server.
class HttpServiceTests(unittest.TestCase):
    # Checks that GET /catalog returns all 10 travel dataset collections with valid non-null ID fields.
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

    # Checks that the /health and root / routes return HTTP 200 and status "ok" when dependencies are installed.
    def test_health(self):
        status, response = dispatch("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "ok")
        root_status, root_response = dispatch("GET", "/")
        self.assertEqual(root_status, 200)
        self.assertEqual(root_response["status"], "ok")

    # Checks that resolve_bind_address binds to 0.0.0.0 and honors Render's PORT as well as AI_AGENT_* overrides.
    def test_resolve_bind_address_supports_render_port_and_explicit_overrides(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(resolve_bind_address(), ("0.0.0.0", 8001))
        with patch.dict(os.environ, {"PORT": "10000"}, clear=True):
            self.assertEqual(resolve_bind_address(), ("0.0.0.0", 10000))
        with patch.dict(os.environ, {"PORT": "10000", "AI_AGENT_HOST": "127.0.0.1", "AI_AGENT_PORT": "8005"}, clear=True):
            self.assertEqual(resolve_bind_address(), ("127.0.0.1", 8005))

    # Checks that the number of recommended candidate attractions (top_k) automatically increases for longer trips.
    def test_default_candidate_count_scales_to_trip_length(self):
        self.assertEqual(validate_payload(VALID)["top_k"], 12)
        self.assertEqual(validate_payload({**VALID, "number_of_days": 7})["top_k"], 21)

    # Checks that /health returns HTTP 503 with setup instructions if a Python library like pandas is missing.
    def test_health_reports_missing_runtime_packages(self):
        with patch("http_service.missing_runtime_dependencies", return_value=["pandas"]):
            status, response = dispatch("GET", "/health")
        self.assertEqual(status, 503)
        self.assertEqual(response["missing_dependencies"], ["pandas"])
        self.assertIn(".venv", response["install_command"])

    # Checks that starting the server exits immediately with a helpful .venv install command when packages are missing.
    def test_server_startup_fails_fast_with_virtualenv_instructions(self):
        with patch("http_service.missing_runtime_dependencies", return_value=["pandas"]):
            with self.assertRaisesRegex(SystemExit, "\\.venv.*requirements.txt"):
                import http_service
                http_service.main()

    # Starts a real local HTTP server on a random port and verifies a live GET /health network request succeeds.
    def test_health_http_endpoint(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), ItineraryHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{server.server_port}/health") as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.load(response)["service"], "smarttrip-itinerary")
            head_req = Request(f"http://127.0.0.1:{server.server_port}/", method="HEAD")
            with urlopen(head_req) as head_resp:
                self.assertEqual(head_resp.status, 200)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # Checks that POST /validate-destination accepts a known place inside a trained Nepal district.
    def test_destination_validator_accepts_a_place_in_trained_district_data(self):
        status, response = dispatch(
            "POST", "/validate-destination", {"destination": "Sandakpur"},
            ranker_factory=FakeRanker,
        )
        self.assertEqual(status, 200)
        self.assertEqual(response["district_id"], "D007")
        self.assertTrue(response["supported"])

    # Checks that POST /validate-destination rejects places outside SmartTrip's 7 trained districts with HTTP 422.
    def test_destination_validator_returns_a_specific_out_of_scope_error(self):
        status, response = dispatch(
            "POST", "/validate-destination", {"destination": "Paris"},
            ranker_factory=lambda: FakeRanker(resolves=False),
        )
        self.assertEqual(status, 422)
        self.assertIn("outside SmartTrip's seven trained districts", response["error"])

    # Checks that generate_itinerary forwards validated fields cleanly to ItineraryService and converts NumPy types to plain JSON values.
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

    # Checks that invalid inputs like 0 travelers or an empty interests list are rejected with HTTP 422.
    def test_invalid_request_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_payload({**VALID, "travelers": 0})
        status, response = dispatch("POST", "/generate-itinerary", {**VALID, "interests": []})
        self.assertEqual(status, 422)
        self.assertIn("interests", response["error"])

    # Checks that domain errors (such as missing DoTM bus routes) return a clean, user-safe 422 error message.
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

    # Checks that UnsupportedDestinationError during itinerary generation returns a clear 422 out-of-scope message.
    def test_out_of_scope_generation_error_stays_specific(self):
        class UnsupportedService:
            def generate_full_itinerary(self, **kwargs):
                raise UnsupportedDestinationError(
                    "Requested destination is outside SmartTrip's seven trained districts or destination data."
                )

        status, response = dispatch("POST", "/generate-itinerary", VALID, service_factory=UnsupportedService)
        self.assertEqual(status, 422)
        self.assertIn("outside SmartTrip's seven trained districts", response["error"])

    # Checks that budget metadata and unpriced attraction IDs pass through HTTP serialization intact.
    def test_budget_semantics_and_unknown_prices_are_preserved(self):
        result = generate_itinerary(VALID, service_factory=FakeItineraryService)
        budget = result["budget_optimization"]
        self.assertFalse(budget["budget_semantics"]["optimized_is_actual_spending"])
        self.assertEqual(budget["price_sources"]["attraction_fee_status"], "unknown")
        self.assertEqual(budget["price_sources"]["unpriced_attraction_ids"], ["a1"])

    # Checks that sub-district landmarks, misspelled towns (like "baldhunga"), and GPS points inside district polygons resolve to the right district.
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

        # Ensure a trip to "baldhunga" schedules Ilam attractions rather than wrongly falling back to Kathmandu temples.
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

        # Verify GPS boundary matching resolves coordinates inside Kaski (d001) even for an unlisted camp name.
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

    # Checks that generating a 3-day trek itinerary for Annapurna Base Camp succeeds with attractions, a hotel, and transport fare.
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
