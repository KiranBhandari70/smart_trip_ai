from services.transportation_service import (
    TransportationService,
)


def test_service_initializes():

    service = TransportationService()

    assert service.fare_type == "normal"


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


def test_unknown_destination():

    service = TransportationService()

    result = service.best(
        "Kakadbhitta",
        "Completely Fake Destination",
    )

    assert result is None


def test_unknown_origin():

    service = TransportationService()

    result = service.best(
        "Completely Fake Origin",
        "Pokhara",
    )

    assert result is None


def test_invalid_fare_type():

    try:

        TransportationService(
            fare_type="fake"
        )

        assert False

    except ValueError:

        assert True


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