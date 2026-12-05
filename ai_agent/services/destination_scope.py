# Destination scope validation service for Smart Trip AI.
# Ensures requested travel places belong to one of the seven trained Nepal districts, extracts coordinates, and suggests best-fit destinations.

import math
from typing import Any, Optional


# Custom exception raised when a user asks for a place outside the seven supported districts
class UnsupportedDestinationError(ValueError):
    pass


# Standard user-facing message returned when an unsupported destination is requested
ERROR_MESSAGE = (
    "Requested destination is outside SmartTrip's seven trained districts or destination data."
)


# Helper that calls ranker.get_requested_destination with optional coordinates while supporting simpler test fakes
def _call_get_requested_destination(
    ranker,
    destination: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
):
    try:
        return ranker.get_requested_destination(
            destination,
            latitude=latitude,
            longitude=longitude,
        )
    except TypeError:
        return ranker.get_requested_destination(destination)


# Validate that a destination name or coordinate pair maps to one of Smart Trip AI's seven trained districts
def validate_trained_destination(
    ranker,
    destination: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
):
    # Step 1: Try direct lookup in the recommendation ranker's destination and district tables
    requested = _call_get_requested_destination(
        ranker,
        destination,
        latitude=latitude,
        longitude=longitude,
    )
    district_values = ranker.districts.get("district_id")
    supported_ids = set()
    if district_values is not None:
        supported_ids = set(district_values.astype(str).str.strip().str.lower())

    # Step 2: Fall back to gazetteer, attraction names, and polygon boundary checks if direct lookup missed
    district_id = str((requested or {}).get("district_id") or "").strip().lower()
    if (not requested or not district_id or district_id not in supported_ids) and hasattr(ranker, "destinations"):
        from services.district_boundaries import resolve_place_in_trained_districts
        boundary_resolved = resolve_place_in_trained_districts(
            destination,
            latitude=latitude,
            longitude=longitude,
            destinations_df=getattr(ranker, "destinations", None),
            districts_df=getattr(ranker, "districts", None),
            attractions_df=getattr(getattr(ranker, "knn", None), "attractions", None),
        )
        if boundary_resolved:
            b_dist_id = str(boundary_resolved.get("district_id") or "").strip().lower()
            if b_dist_id in supported_ids:
                requested = boundary_resolved
                district_id = b_dist_id

    # Step 3: Reject places that still fall outside the seven trained districts
    if not requested or not district_id or district_id not in supported_ids:
        raise UnsupportedDestinationError(ERROR_MESSAGE)
    return requested


# Parse and validate a latitude/longitude pair as finite floating-point numbers
def _finite_pair(latitude: Any, longitude: Any):
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(lat) or not math.isfinite(lon):
        return None
    return lat, lon


# Extract the best available (latitude, longitude) tuple for a validated destination record
def destination_coordinates(ranker, requested):
    if not isinstance(requested, dict):
        return None
    # Check nested destination row first, then top-level fields
    destination = requested.get("destination")
    if destination is not None:
        getter = (
            destination.get
            if hasattr(destination, "get")
            else lambda key, default=None: destination[key] if key in destination else default
        )
        pair = _finite_pair(getter("latitude"), getter("longitude"))
        if pair:
            return pair
    pair = _finite_pair(requested.get("latitude"), requested.get("longitude"))
    if pair:
        return pair
    # Fall back to matching rows in the ranker's destinations or districts DataFrames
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


# Suggest the highest-scoring trained destination when the user has not chosen a specific place yet
def suggest_trained_destination(
    ranker,
    interests: list[str] | None = None,
    season: str | None = None,
    travel_type: str | None = None,
    origin: str | None = None,
) -> dict:
    # Normalize interest tags and enrich them using the selected travel style
    requested_interests = [
        str(item).strip().lower()
        for item in (interests or [])
        if str(item).strip()
    ]
    travel_style = str(travel_type or "").strip().lower()
    if travel_style == "adventure" and "adventure" not in requested_interests:
        requested_interests.append("adventure")
    elif travel_style == "family" and "culture" not in requested_interests:
        requested_interests.append("culture")

    origin_clean = str(origin or "").strip().lower()
    candidates = ["Pokhara", "Chitwan", "Lalitpur", "Bhaktapur", "Ilam", "Mustang", "Kathmandu"]
    best_name = "Pokhara"
    best_score = -1.0

    # Score each of the seven trained hubs (skipping the user's starting city) and keep the top average match
    for candidate in candidates:
        if origin_clean and candidate.lower() == origin_clean and len(candidates) > 1:
            continue
        try:
            resolved = validate_trained_destination(ranker, candidate)
            coords = destination_coordinates(ranker, resolved)
            if not coords or not hasattr(ranker, "rank"):
                continue
            ranked = ranker.rank(
                interests=requested_interests or ["nature", "culture"],
                destination=candidate,
                season=season or "autumn",
                user_latitude=coords[0],
                user_longitude=coords[1],
                max_distance_km=50.0,
                preferred_duration_hours=2.0,
                top_k=5,
            )
            if ranked:
                avg_score = sum(
                    float(item.get("final_score") or item.get("score") or 0.0)
                    for item in ranked
                ) / len(ranked)
                if avg_score > best_score:
                    best_score = avg_score
                    best_name = str(resolved.get("name") or candidate)
        except Exception:
            continue

    # Return the winning destination along with its district ID and GPS coordinates
    resolved = validate_trained_destination(ranker, best_name)
    coords = destination_coordinates(ranker, resolved)
    result = {
        "supported": True,
        "suggested": True,
        "destination": str(resolved.get("name") or best_name),
        "district_id": str(resolved.get("district_id")),
    }
    if coords:
        result["latitude"] = coords[0]
        result["longitude"] = coords[1]
    return result
