"""Validate a requested place against the recommendation model's trained data."""

import math


class UnsupportedDestinationError(ValueError):
    """Raised when a place cannot be tied to one of the trained districts."""


ERROR_MESSAGE = (
    "Requested destination is outside SmartTrip's seven trained districts or destination data."
)


def validate_trained_destination(ranker, destination: str):
    """Resolve a district or catalog destination and return its district mapping."""
    requested = ranker.get_requested_destination(destination)
    district_values = ranker.districts.get("district_id")
    supported_ids = set()
    if district_values is not None:
        supported_ids = set(district_values.astype(str).str.strip().str.lower())
    district_id = str((requested or {}).get("district_id") or "").strip().lower()
    if not requested or not district_id or district_id not in supported_ids:
        raise UnsupportedDestinationError(ERROR_MESSAGE)
    return requested


def _finite_pair(latitude, longitude):
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(lat) or not math.isfinite(lon):
        return None
    return lat, lon


def destination_coordinates(ranker, requested):
    """Return trained-data coordinates for a resolved destination or district."""
    if not isinstance(requested, dict):
        return None
    destination = requested.get("destination")
    if destination is not None:
        getter = destination.get if hasattr(destination, "get") else lambda key, default=None: destination[key] if key in destination else default
        pair = _finite_pair(getter("latitude"), getter("longitude"))
        if pair:
            return pair
    district_id = str(requested.get("district_id") or "").strip().lower()
    destinations = getattr(ranker, "destinations", None)
    if district_id and destinations is not None and not destinations.empty and "district_id" in destinations.columns:
        rows = destinations[
            destinations["district_id"].astype(str).str.strip().str.lower() == district_id
        ]
        for _, row in rows.iterrows():
            pair = _finite_pair(row.get("latitude"), row.get("longitude"))
            if pair:
                return pair
    districts = getattr(ranker, "districts", None)
    if district_id and districts is not None and not districts.empty and "district_id" in districts.columns:
        rows = districts[
            districts["district_id"].astype(str).str.strip().str.lower() == district_id
        ]
        for _, row in rows.iterrows():
            pair = _finite_pair(row.get("latitude"), row.get("longitude"))
            if pair:
                return pair
    return None
