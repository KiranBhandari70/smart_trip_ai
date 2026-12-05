# This test file checks the RouteMatrix class that loads official Department of Transport Management (DoTM) bus routes.
# It verifies route counts, exact fare lookups, case-insensitive city matching, and safe handling of missing routes.
from models.transportation.route_matrix import RouteMatrix


# Checks that RouteMatrix loads all 280 official bus routes across 44 starting cities and 126 destinations.
def test_route_matrix_loads():

    matrix = RouteMatrix()

    stats = matrix.statistics()

    assert stats["total_routes"] == 280
    assert stats["unique_origins"] == 44
    assert stats["unique_destinations"] == 126


# Checks that looking up Kakadbhitta to Pokhara returns the exact distance and normal, deluxe, and super-deluxe fares.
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


# Checks that extra spaces and uppercase/lowercase differences in city names still match the right route.
def test_case_and_whitespace_normalization():

    matrix = RouteMatrix()

    route = matrix.get_route(
        "  kakadbhitta ",
        "  POKHARA ",
    )

    assert route is not None
    assert route["origin"] == "Kakadbhitta"
    assert route["destination"] == "Pokhara"


# Checks that searching for unknown cities safely returns None.
def test_unknown_route():

    matrix = RouteMatrix()

    route = matrix.get_route(
        "Unknown Origin",
        "Unknown Destination",
    )

    assert route is None


# Checks that has_route returns True for real routes and False for non-existent routes.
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


# Checks that get_routes_from returns only bus routes departing from Kathmandu.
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


# Checks that get_destinations returns a non-empty list of cities reachable from Kathmandu.
def test_destinations_from_origin():

    matrix = RouteMatrix()

    destinations = matrix.get_destinations(
        "Kathmandu"
    )

    assert isinstance(destinations, list)
    assert len(destinations) > 0


# Checks that RouteMatrix never invents a fake route when no direct bus exists to a fake destination.
def test_missing_direct_route_does_not_create_fake_route():

    matrix = RouteMatrix()

    route = matrix.get_route(
        "Kathmandu",
        "A Completely Fake Destination",
    )

    assert route is None
