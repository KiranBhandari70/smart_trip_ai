from models.transportation.beam_search import (
    BeamSearch,
)


def test_beam_search_initializes():

    searcher = BeamSearch()

    assert searcher.beam_width == 5
    assert searcher.max_legs == 4
    assert searcher.fare_type == "normal"


def test_direct_route():

    searcher = BeamSearch()

    result = searcher.direct_route(
        "Kakadbhitta",
        "Pokhara",
    )

    assert result is not None

    assert result.total_legs == 1
    assert result.locations == [
        "Kakadbhitta",
        "Pokhara",
    ]

    assert result.total_distance_km == 565.0
    assert result.total_fare_npr == 1982.0


def test_beam_search_finds_real_route():

    searcher = BeamSearch(
        beam_width=5,
        max_legs=3,
    )

    paths = searcher.search(
        "Kakadbhitta",
        "Pokhara",
    )

    assert len(paths) > 0

    best = paths[0]

    assert best.locations[0] == "Kakadbhitta"
    assert best.locations[-1] == "Pokhara"

    assert best.total_distance_km > 0
    assert best.total_fare_npr > 0


def test_search_only_returns_destination_paths():

    searcher = BeamSearch(
        beam_width=5,
        max_legs=3,
    )

    paths = searcher.search(
        "Kakadbhitta",
        "Pokhara",
    )

    for path in paths:

        assert (
            path.locations[-1].lower()
            == "pokhara"
        )


def test_search_does_not_create_fake_route():

    searcher = BeamSearch()

    paths = searcher.search(
        "Kakadbhitta",
        "Completely Fake Destination",
    )

    assert paths == []


def test_unknown_origin():

    searcher = BeamSearch()

    paths = searcher.search(
        "Completely Fake Origin",
        "Pokhara",
    )

    assert paths == []


def test_invalid_fare_type():

    try:

        BeamSearch(
            fare_type="fake"
        )

        assert False

    except ValueError:

        assert True


def test_different_fare_types():

    normal = BeamSearch(
        fare_type="normal"
    )

    deluxe = BeamSearch(
        fare_type="deluxe"
    )

    normal_route = normal.direct_route(
        "Kakadbhitta",
        "Pokhara",
    )

    deluxe_route = deluxe.direct_route(
        "Kakadbhitta",
        "Pokhara",
    )

    assert normal_route is not None
    assert deluxe_route is not None

    assert (
        normal_route.total_fare_npr
        == 1982.0
    )

    assert (
        deluxe_route.total_fare_npr
        == 2379.0
    )


def test_no_cycles_in_paths():

    searcher = BeamSearch(
        beam_width=10,
        max_legs=4,
    )

    paths = searcher.search(
        "Kakadbhitta",
        "Pokhara",
    )

    for path in paths:

        normalized = [
            location.strip().lower()
            for location in path.locations
        ]

        assert len(normalized) == len(
            set(normalized)
        )