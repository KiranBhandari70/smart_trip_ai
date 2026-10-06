import pytest

from models.transportation.haversine import (
    haversine_distance,
    coordinate_distance,
)


def test_same_coordinate():
    distance = haversine_distance(
        27.7172,
        85.3240,
        27.7172,
        85.3240,
    )

    assert distance == pytest.approx(0.0, abs=0.0001)


def test_one_degree_at_equator():
    distance = haversine_distance(
        0.0,
        0.0,
        0.0,
        1.0,
    )

    assert distance == pytest.approx(
        111.195,
        abs=0.01,
    )


def test_reverse_coordinates():
    forward = haversine_distance(
        27.7172,
        85.3240,
        28.2096,
        83.9856,
    )

    reverse = haversine_distance(
        28.2096,
        83.9856,
        27.7172,
        85.3240,
    )

    assert forward == pytest.approx(
        reverse,
        abs=0.000001,
    )


def test_coordinate_tuple():
    distance = coordinate_distance(
        (27.7172, 85.3240),
        (28.2096, 83.9856),
    )

    assert distance > 0


def test_distance_is_positive():
    distance = haversine_distance(
        27.7172,
        85.3240,
        28.2096,
        83.9856,
    )

    assert distance > 0