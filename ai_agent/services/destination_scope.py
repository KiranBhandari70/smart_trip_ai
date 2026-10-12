"""Validate a requested place against the recommendation model's trained data."""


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
