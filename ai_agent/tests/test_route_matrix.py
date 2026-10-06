from models.transportation.route_matrix import RouteMatrix


def test_route_matrix_loads():

    matrix = RouteMatrix()

    stats = matrix.statistics()

    assert stats["total_routes"] == 280
    assert stats["unique_origins"] == 44
    assert stats["unique_destinations"] == 126


def test_real_route_lookup():

    matrix = RouteMatrix()

    route = matrix.get_route(
        "Kakadbhitta",
        "Pokhara",
    )

    assert route is not None

    assert route["origin"] == "Kakadbhitta"
    assert route["destination"] == "Pokhara"

    assert route["distance_km"] == 565.0

    assert route["normal_fare_npr"] == 1982.0
    assert route["deluxe_fare_npr"] == 2379.0
    assert route["super_deluxe_fare_npr"] == 2854.0


def test_case_and_whitespace_normalization():

    matrix = RouteMatrix()

    route = matrix.get_route(
        "  kakadbhitta ",
        "  POKHARA ",
    )

    assert route is not None
    assert route["origin"] == "Kakadbhitta"
    assert route["destination"] == "Pokhara"


def test_unknown_route():

    matrix = RouteMatrix()

    route = matrix.get_route(
        "Unknown Origin",
        "Unknown Destination",
    )

    assert route is None


def test_has_route():

    matrix = RouteMatrix()

    assert matrix.has_route(
        "Kakadbhitta",
        "Pokhara",
    )

    assert not matrix.has_route(
        "Unknown",
        "Unknown",
    )


def test_routes_from_origin():

    matrix = RouteMatrix()

    routes = matrix.get_routes_from(
        "Kathmandu"
    )

    assert len(routes) > 0
    assert all(
        routes["origin"].str.lower()
        == "kathmandu"
    )


def test_destinations_from_origin():

    matrix = RouteMatrix()

    destinations = matrix.get_destinations(
        "Kathmandu"
    )

    assert isinstance(destinations, list)
    assert len(destinations) > 0


def test_missing_direct_route_does_not_create_fake_route():

    matrix = RouteMatrix()

    route = matrix.get_route(
        "Kathmandu",
        "A Completely Fake Destination",
    )

    assert route is None