# This test file checks the Haversine GPS distance functions used to measure kilometers between two map coordinates.
# It verifies zero distance for identical points, known equator distance, direction symmetry, and tuple inputs.
import pytest

from models.transportation.haversine import (
    haversine_distance,
    coordinate_distance,
)


# Checks that measuring distance from a location to itself returns 0 km.
def test_same_coordinate():
    distance = haversine_distance(
        27.7172,
        85.3240,
        27.7172,
        85.3240,
    )

    assert distance == pytest.approx(0.0, abs=0.0001)


# Checks that 1 degree of longitude along the equator equals roughly 111.195 km on Earth.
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


# Checks that distance from Kathmandu to Pokhara equals the distance from Pokhara back to Kathmandu.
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


# Checks that coordinate_distance accepts (latitude, longitude) tuples and returns a positive distance.
def test_coordinate_tuple():
    distance = coordinate_distance(
        (27.7172, 85.3240),
        (28.2096, 83.9856),
    )

    assert distance > 0


# Checks that the straight-line distance between two different Nepal cities is strictly greater than zero.
def test_distance_is_positive():
    distance = haversine_distance(
        27.7172,
        85.3240,
        28.2096,
        83.9856,
    )

    assert distance > 0
