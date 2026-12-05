# This test file checks the Google Routes API integration used as a fallback when no local DoTM bus fare is found.
# It verifies that API keys are sent safely in headers and transit fares in NPR are parsed accurately.
from services.transportation_service import TransportationService
from integrations.maps.google_routes import GoogleRoutesClient


# Mock HTTP response returning a sample 123 km Google transit route with a 950.50 NPR fare.
class Response:
    def raise_for_status(self):
        pass

    def json(self):
        return {"routes": [{"distanceMeters": 123000, "duration": "14400s", "travelAdvisory": {
            "transitFare": {"currencyCode": "NPR", "units": "950", "nanos": 500000000},
        }}]}


# Mock HTTP session that records outgoing POST request arguments so tests can inspect headers and JSON body.
class Session:
    def __init__(self):
        self.request = None

    def post(self, *args, **kwargs):
        self.request = (args, kwargs)
        return Response()


# Checks that GoogleRoutesClient puts the API key in the X-Goog-Api-Key header (not the URL) and requests transitFare.
def test_google_routes_client_requests_transit_fare_without_putting_key_in_url():
    session = Session()
    client = GoogleRoutesClient(api_key="test-key", session=session)
    result = client.compute_route({"address": "Kathmandu, Nepal"}, {"address": "Kaski, Nepal"}, travel_mode="TRANSIT")
    args, kwargs = session.request
    assert result["available"] is True
    assert kwargs["headers"]["X-Goog-Api-Key"] == "test-key"
    assert "key" not in kwargs.get("params", {})
    assert kwargs["json"]["travelMode"] == "TRANSIT"
    assert kwargs["json"]["origin"] == {"address": "Kathmandu, Nepal"}
    assert "transitFare" in kwargs["headers"]["X-Goog-FieldMask"]


# Checks that TransportationService falls back to live Google Routes transit fares when the local DoTM dataset has no match.
def test_transport_uses_live_google_transit_fare_after_data_lookup_misses():
    class RoutesClient:
        configured = True

        def compute_route(self, origin, destination, travel_mode):
            return {"available": True, "routes": Response().json()["routes"]}

    service = TransportationService(routes_client=RoutesClient())
    service.direct = lambda **_: None
    service.recommend = lambda **_: []
    service._find_dataset_path = lambda *_: None
    result = service.best("Kathmandu", "Kaski")
    assert result["source_type"] == "google_routes_api"
    assert result["fare_available"] is True
    assert result["total_fare_npr"] == 950.5
    assert result["total_distance_km"] == 123
