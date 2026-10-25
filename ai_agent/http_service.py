"""Private HTTP adapter for the existing itinerary pipeline.

Run from ``ai_agent`` with ``python -m http_service``. The service binds to
loopback by default so it is not exposed directly to Flutter or the network.
"""

from dataclasses import asdict, is_dataclass
from datetime import date, datetime, time
import json
import math
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


REQUIRED_FIELDS = (
    "origin", "destination", "interests", "season", "number_of_days",
    "travelers", "budget", "user_latitude", "user_longitude",
)
OPTIONAL_DEFAULTS = {
    "fare_type": "normal",
    "hotel_max_price_per_night": 6000.0,
    "max_distance_km": 50.0,
    "preferred_duration_hours": 2.0,
    "top_k": 12,
}


class RequestValidationError(ValueError):
    pass


def validate_destination(payload: Any, ranker_factory=None) -> dict:
    if not isinstance(payload, dict):
        raise RequestValidationError("Request body must be a JSON object.")
    destination = payload.get("destination")
    if not isinstance(destination, str) or not destination.strip():
        raise RequestValidationError("destination must be a non-empty string.")
    if ranker_factory is None:
        from models.recommendation.recommendation_ranker import RecommendationRanker
        ranker_factory = RecommendationRanker
    from services.destination_scope import validate_trained_destination
    resolved = validate_trained_destination(ranker_factory(), destination.strip())
    return {
        "supported": True,
        "destination": str(resolved.get("name") or destination.strip()),
        "district_id": str(resolved.get("district_id")),
    }


def get_catalog():
    """Return the complete trained Nepal travel catalog for grounded chat."""
    import pandas as pd
    from models.recommendation.recommendation_ranker import RecommendationRanker
    ranker = RecommendationRanker()
    destinations = ranker.destinations.merge(
        ranker.districts[["district_id", "district_name"]], on="district_id", how="left"
    )
    attractions_path = os.path.join(os.path.dirname(__file__), "data", "processed", "attractions.csv")
    attractions = pd.read_csv(attractions_path)
    attractions["destination_id"] = attractions["destination_id"].astype(str).str.strip().str.lower()
    attractions = attractions.merge(
        destinations[["destination_id", "destination_name", "district_name"]],
        on="destination_id", how="left",
    )
    columns = lambda frame, names: [name for name in names if name in frame.columns]
    return to_json_safe({
        "districts": ranker.districts[columns(ranker.districts, ["district_id", "district_name", "province", "description"])].to_dict("records"),
        "destinations": destinations[columns(destinations, ["destination_id", "destination_name", "destination_type", "description", "district_name", "recommended_days"])].to_dict("records"),
        "attractions": attractions[columns(attractions, ["attraction_id", "attraction_name", "category", "description", "best_season", "estimated_visit_duration", "destination_name", "district_name"])].to_dict("records"),
    })


def validate_payload(payload: Any) -> dict:
    if not isinstance(payload, dict):
        raise RequestValidationError("Request body must be a JSON object.")
    missing = [key for key in REQUIRED_FIELDS if key not in payload]
    if missing:
        raise RequestValidationError("Missing required fields: " + ", ".join(missing))
    for key in ("origin", "destination", "season"):
        if not isinstance(payload[key], str) or not payload[key].strip():
            raise RequestValidationError(f"{key} must be a non-empty string.")
    interests = payload["interests"]
    if not isinstance(interests, list) or not interests or any(
        not isinstance(value, str) or not value.strip() for value in interests
    ):
        raise RequestValidationError("interests must be a non-empty array of strings.")
    for key, minimum, maximum in (
        ("number_of_days", 1, 30), ("travelers", 1, 20), ("top_k", 1, 100),
    ):
        value = payload.get(key, 20 if key == "top_k" else None)
        if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
            raise RequestValidationError(f"{key} must be an integer from {minimum} to {maximum}.")
    for key in (
        "budget", "user_latitude", "user_longitude", "hotel_max_price_per_night",
        "max_distance_km", "preferred_duration_hours",
    ):
        value = payload.get(key, OPTIONAL_DEFAULTS.get(key))
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise RequestValidationError(f"{key} must be a finite number.")
        if key in ("budget", "hotel_max_price_per_night", "max_distance_km", "preferred_duration_hours") and value <= 0:
            raise RequestValidationError(f"{key} must be greater than zero.")
    if "rooms" in payload and (isinstance(payload["rooms"], bool) or not isinstance(payload["rooms"], int) or payload["rooms"] < 1):
        raise RequestValidationError("rooms must be a positive integer.")
    if payload.get("fare_type", "normal") not in {"old", "normal", "deluxe", "super_deluxe"}:
        raise RequestValidationError("fare_type is unsupported.")

    normalized = {**OPTIONAL_DEFAULTS, **payload}
    normalized["origin"] = payload["origin"].strip()
    normalized["destination"] = payload["destination"].strip()
    normalized["season"] = payload["season"].strip()
    normalized["interests"] = [interest.strip() for interest in interests]
    return normalized


def to_json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if is_dataclass(value):
        return to_json_safe(asdict(value))
    if isinstance(value, dict):
        return {str(key): to_json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_json_safe(item) for item in value]
    if hasattr(value, "tolist"):
        return to_json_safe(value.tolist())
    if hasattr(value, "item"):
        return to_json_safe(value.item())
    raise TypeError(f"Value of type {type(value).__name__} is not JSON serializable.")


def generate_itinerary(payload: dict, service_factory=None) -> dict:
    request = validate_payload(payload)
    if service_factory is None:
        from services.itinerary_service import ItineraryService
        service_factory = ItineraryService
    result = service_factory().generate_full_itinerary(
        origin=request["origin"],
        destination=request["destination"],
        interests=request["interests"],
        season=request["season"],
        number_of_days=request["number_of_days"],
        travelers=request["travelers"],
        budget=request["budget"],
        user_latitude=request["user_latitude"],
        user_longitude=request["user_longitude"],
        rooms=request.get("rooms"),
        hotel_max_price_per_night=request["hotel_max_price_per_night"],
        max_distance_km=request["max_distance_km"],
        preferred_duration_hours=request["preferred_duration_hours"],
        top_k=request["top_k"],
        fare_type=request["fare_type"],
    )
    safe_result = to_json_safe(result)
    if not isinstance(safe_result, dict) or not isinstance(safe_result.get("final_itinerary"), dict):
        raise TypeError("Itinerary service returned an invalid response shape.")
    return safe_result


def dispatch(method: str, path: str, body: Any = None, service_factory=None, ranker_factory=None):
    if method == "GET" and path == "/health":
        return 200, {"status": "ok", "service": "smarttrip-itinerary"}
    if method == "POST" and path == "/validate-destination":
        try:
            return 200, validate_destination(body, ranker_factory=ranker_factory)
        except RequestValidationError as exc:
            return 422, {"error": str(exc)}
        except Exception as exc:
            from services.destination_scope import UnsupportedDestinationError
            if isinstance(exc, UnsupportedDestinationError):
                return 422, {"error": str(exc)}
            return 500, {"error": "Destination validation failed."}
    if method == "GET" and path == "/catalog":
        try:
            return 200, get_catalog()
        except Exception:
            return 500, {"error": "Travel catalog is unavailable."}
    if method != "POST" or path != "/generate-itinerary":
        return 404, {"error": "Not found."}
    try:
        return 200, generate_itinerary(body, service_factory=service_factory)
    except RequestValidationError as exc:
        return 422, {"error": str(exc)}
    except (ValueError, RuntimeError) as exc:
        # Return controlled domain failures without leaking arbitrary exception
        # text, local paths, or implementation details.
        message = str(exc).lower()
        if "outside smarttrip's seven trained districts" in message:
            error = "Requested destination is outside SmartTrip's seven trained districts or destination data."
        elif "transportation route" in message or "dotm" in message:
            error = "A transportation route is unavailable for the requested origin and destination."
        elif "accommodation" in message:
            error = "Accommodation is unavailable for the selected destination and preferences."
        elif "budget constraint" in message or "fixed costs" in message:
            error = "Source-backed fixed trip costs exceed the available budget."
        elif "schedule" in message or "attraction" in message or "itinerary ga" in message:
            error = "The selected activities cannot be scheduled within the requested daily constraints."
        else:
            error = "Itinerary generation is infeasible for the provided trip preferences."
        return 422, {"error": error}
    except Exception:
        return 500, {"error": "Itinerary generation failed."}


class ItineraryHandler(BaseHTTPRequestHandler):
    def _respond(self, status: int, payload: dict):
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        status, payload = dispatch("GET", self.path)
        self._respond(status, payload)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError):
            self._respond(400, {"error": "Request body must be valid JSON."})
            return
        status, payload = dispatch("POST", self.path, body)
        self._respond(status, payload)

    def log_message(self, format, *args):
        print("[smarttrip-ai] " + format % args)


def main():
    host = os.getenv("AI_AGENT_HOST", "127.0.0.1")
    port = int(os.getenv("AI_AGENT_PORT", "8001"))
    server = ThreadingHTTPServer((host, port), ItineraryHandler)
    print(f"SmartTrip itinerary service listening on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
