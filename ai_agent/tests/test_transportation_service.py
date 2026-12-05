# This test file checks TransportationService, which finds bus fares and multi-stop routes between cities in Nepal.
# It tests official DoTM direct fares, reverse routes, hub aliases, Mustang mountain jeep legs, and Google Routes fallback.
from services.transportation_service import (
    TransportationService,
)


# Checks that TransportationService defaults to the "normal" bus fare class.
def test_service_initializes():

    service = TransportationService()

    assert service.fare_type == "normal"


# Checks that a direct lookup from Kakadbhitta to Pokhara returns the official DoTM bus distance and fare.
def test_direct_recommendation():

    service = TransportationService()

    result = service.direct(
        "Kakadbhitta",
        "Pokhara",
    )

    assert result is not None

    assert result["origin"] == "Kakadbhitta"
    assert result["destination"] == "Pokhara"

    assert result["total_legs"] == 1

    assert result["total_distance_km"] == 565.0
    assert result["total_fare_npr"] == 1982.0

    assert result["transport_type"] == "bus"
    assert result["source_type"] == "dotm_official_fare"


# Checks that recommend() returns ranked route options starting with rank 1 and positive distance/fare.
def test_recommendation():

    service = TransportationService()

    results = service.recommend(
        "Kakadbhitta",
        "Pokhara",
        top_k=3,
    )

    assert len(results) > 0

    best = results[0]

    assert best["rank"] == 1
    assert best["origin"] == "Kakadbhitta"
    assert best["destination"] == "Pokhara"

    assert best["total_distance_km"] > 0
    assert best["total_fare_npr"] > 0


# Checks that each recommended route includes detailed leg dictionaries with route ID, distance, and fare fields.
def test_recommendation_contains_legs():

    service = TransportationService()

    results = service.recommend(
        "Kakadbhitta",
        "Pokhara",
        top_k=1,
    )

    assert len(results) == 1

    result = results[0]

    assert len(result["legs"]) >= 1

    leg = result["legs"][0]

    assert "dotm_route_id" in leg
    assert "origin" in leg
    assert "destination" in leg
    assert "distance_km" in leg
    assert "fare_npr" in leg
    assert "fare_type" in leg


# Checks that best() marks the fare as unavailable when the destination city does not exist.
def test_unknown_destination():

    service = TransportationService()

    result = service.best(
        "Kakadbhitta",
        "Completely Fake Destination",
    )

    assert result["source_type"] == "fare_unavailable"
    assert result["total_fare_npr"] is None


# Checks that best() marks the fare as unavailable when the origin city does not exist.
def test_unknown_origin():

    service = TransportationService()

    result = service.best(
        "Completely Fake Origin",
        "Pokhara",
    )

    assert result["source_type"] == "fare_unavailable"
    assert result["total_fare_npr"] is None


# Checks that Google Routes transit fare is queried only when no local dataset route exists.
def test_google_transit_fare_is_used_only_when_no_dataset_route_exists():
    class RoutesClient:
        configured = True

        def compute_route(self, origin, destination, travel_mode):
            assert origin == {"address": "Somewhere, Nepal"}
            assert destination == {"address": "Elsewhere, Nepal"}
            assert travel_mode == "TRANSIT"
            return {
                "available": True,
                "routes": [{
                    "distanceMeters": 100000,
                    "duration": "14400s",
                    "travelAdvisory": {"transitFare": {"currencyCode": "NPR", "units": "950", "nanos": 500000000}},
                }],
            }

    service = TransportationService(routes_client=RoutesClient())
    service.direct = lambda **_: None
    service.recommend = lambda **_: []
    service._find_dataset_path = lambda *_: None
    route = service.best("Somewhere", "Elsewhere")
    assert route["source_type"] == "google_routes_api"
    assert route["fare_available"] is True
    assert route["total_fare_npr"] == 950.5


# Checks that initializing TransportationService with an unsupported fare class raises ValueError.
def test_invalid_fare_type():

    try:

        TransportationService(
            fare_type="fake"
        )

        assert False

    except ValueError:

        assert True


# Checks that asking for 0 route recommendations (top_k=0) raises ValueError.
def test_invalid_top_k():

    service = TransportationService()

    try:

        service.recommend(
            "Kakadbhitta",
            "Pokhara",
            top_k=0,
        )

        assert False

    except ValueError:

        assert True


# Checks that passing an empty string as the starting city raises ValueError.
def test_empty_origin():

    service = TransportationService()

    try:

        service.recommend(
            "",
            "Pokhara",
        )

        assert False

    except ValueError:

        assert True


# Checks that passing an empty string as the destination city raises ValueError.
def test_empty_destination():

    service = TransportationService()

    try:

        service.recommend(
            "Kakadbhitta",
            "",
        )

        assert False

    except ValueError:

        assert True


# Checks that selecting the "deluxe" fare class returns the official deluxe bus fare.
def test_deluxe_fare():

    service = TransportationService(
        fare_type="deluxe"
    )

    result = service.direct(
        "Kakadbhitta",
        "Pokhara",
    )

    assert result is not None

    assert result["total_fare_npr"] == 2379.0
    assert result["fare_type"] == "deluxe"


# Checks that reverse direction lookup (Pokhara to Kathmandu) resolves the official DoTM highway route.
def test_reverse_direct_dotm_route_pokhara_to_kathmandu():
    service = TransportationService()
    result = service.best("Pokhara", "Kathmandu")
    assert result is not None
    assert result["source_type"] == "dotm_official_fare"
    assert result["origin"] == "Pokhara"
    assert result["destination"] == "Kathmandu"
    assert result["total_distance_km"] == 202.0
    assert result["total_fare_npr"] == 783.0


# Checks district hub alias routes (like Chitwan and Kanyam) and multi-leg mountain routes (Kathmandu -> Pokhara -> Mustang).
def test_hub_alias_dotm_routes_and_mustang_multileg():
    service = TransportationService()

    pokhara_chitwan = service.best("Pokhara", "Chitwan")
    assert pokhara_chitwan["source_type"] == "dotm_official_fare"
    assert pokhara_chitwan["total_fare_npr"] == 488.0
    assert pokhara_chitwan["total_distance_km"] == 127.0

    ktm_kanyam = service.best("Kathmandu", "Kanyam")
    assert ktm_kanyam["source_type"] == "dotm_official_fare"
    assert ktm_kanyam["total_fare_npr"] == 2464.0

    ktm_mustang = service.best("Kathmandu", "Mustang")
    assert ktm_mustang["source_type"] == "dotm_plus_mountain_estimate"
    assert ktm_mustang["locations"] == ["Kathmandu", "Pokhara", "Mustang"]
    assert ktm_mustang["total_distance_km"] == 357.0
    assert ktm_mustang["total_fare_npr"] > 1500.0
