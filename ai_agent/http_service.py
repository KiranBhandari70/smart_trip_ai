# Lightweight HTTP server that exposes Smart Trip AI's recommendation and itinerary engine to the Node.js backend.
# It handles health checks, travel catalog lookups, destination validation, and full personalized itinerary generation over JSON.

from dataclasses import asdict, is_dataclass
from datetime import date, datetime, time
import json
import importlib.util
import logging
import math
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

# Set up module logger and list core third-party ML libraries needed at runtime.
logger = logging.getLogger("smarttrip-ai")
REQUIRED_RUNTIME_MODULES = ("pandas", "numpy", "sklearn")

_CACHED_RANKER = None
_CACHED_SERVICE = None
_CACHED_CATALOG = None
_CACHE_LOCK = threading.Lock()


def _default_ranker():
    global _CACHED_RANKER
    if _CACHED_RANKER is None:
        with _CACHE_LOCK:
            if _CACHED_RANKER is None:
                from models.recommendation.recommendation_ranker import RecommendationRanker
                _CACHED_RANKER = RecommendationRanker()
    return _CACHED_RANKER


def _default_itinerary_service():
    global _CACHED_SERVICE
    if _CACHED_SERVICE is None:
        with _CACHE_LOCK:
            if _CACHED_SERVICE is None:
                from services.itinerary_service import (
                    ItineraryService,
                    _get_shared_accommodation_service,
                    _get_shared_ranker,
                )
                _get_shared_ranker()
                _get_shared_accommodation_service()
                _CACHED_SERVICE = ItineraryService()
    return _CACHED_SERVICE


# Checks whether pandas, numpy, and scikit-learn are installed and returns a list of any missing package names.
def missing_runtime_dependencies() -> list[str]:
    return [name for name in REQUIRED_RUNTIME_MODULES if importlib.util.find_spec(name) is None]


# Define required trip request fields and sensible default values for optional itinerary settings.
REQUIRED_FIELDS = (
    "origin", "destination", "interests", "season", "number_of_days",
    "travelers", "budget",
)
OPTIONAL_DEFAULTS = {
    "fare_type": "normal",
    "hotel_max_price_per_night": 6000.0,
    "max_distance_km": 50.0,
    "preferred_duration_hours": 2.0,
    "top_k": 12,
}


# Custom exception raised when incoming JSON request data fails validation rules.
class RequestValidationError(ValueError):
    pass


# Validates a destination lookup payload and either auto-suggests or resolves a supported Nepal destination dict.
def validate_destination(payload: Any, ranker_factory=None) -> dict:
    # Make sure the request body is a JSON object with a non-empty destination string.
    if not isinstance(payload, dict):
        raise RequestValidationError("Request body must be a JSON object.")
    destination = payload.get("destination")
    if not isinstance(destination, str) or not destination.strip():
        raise RequestValidationError("destination must be a non-empty string.")
    # Lazily load the recommendation ranker and destination scope helpers when needed.
    if ranker_factory is None:
        ranker_factory = _default_ranker
    from services.destination_scope import (
        destination_coordinates,
        suggest_trained_destination,
        validate_trained_destination,
    )
    ranker = ranker_factory()
    cleaned = destination.strip()
    # Automatically pick the best matching trained destination if the user asked Smart Trip AI to suggest one.
    if cleaned.lower() in {"auto", "suggest", "any", "recommended"}:
        return suggest_trained_destination(
            ranker,
            interests=payload.get("interests") if isinstance(payload.get("interests"), list) else None,
            season=payload.get("season") if isinstance(payload.get("season"), str) else None,
            travel_type=payload.get("travel_type") if isinstance(payload.get("travel_type"), str) else None,
            origin=payload.get("origin") if isinstance(payload.get("origin"), str) else None,
        )
    # Otherwise verify that the named place belongs to Smart Trip AI's seven trained districts and attach coordinates.
    lat = payload.get("latitude") if payload.get("latitude") is not None else payload.get("user_latitude")
    lon = payload.get("longitude") if payload.get("longitude") is not None else payload.get("user_longitude")
    resolved = validate_trained_destination(ranker, cleaned, latitude=lat, longitude=lon)
    coords = destination_coordinates(ranker, resolved)
    response = {
        "supported": True,
        "destination": str(resolved.get("name") or cleaned),
        "district_id": str(resolved.get("district_id")),
    }
    if coords:
        response["latitude"] = coords[0]
        response["longitude"] = coords[1]
    return response


# Loads all processed CSV datasets and returns a JSON-safe dictionary containing the full Smart Trip travel catalog.
def get_catalog():
    global _CACHED_CATALOG
    if _CACHED_CATALOG is not None:
        return _CACHED_CATALOG
    import pandas as pd
    # Join destinations with their parent district names from the trained ranker data.
    ranker = _default_ranker()
    destinations = ranker.destinations.merge(
        ranker.districts[["district_id", "district_name"]], on="district_id", how="left"
    )
    # Load attractions and enrich each attraction record with its destination and district names.
    attractions_path = os.path.join(os.path.dirname(__file__), "data", "processed", "attractions.csv")
    attractions = pd.read_csv(attractions_path)
    attractions["destination_id"] = attractions["destination_id"].astype(str).str.strip().str.lower()
    attractions = attractions.merge(
        destinations[["destination_id", "destination_name", "district_name"]],
        on="destination_id", how="left",
    )
    data_dir = os.path.join(os.path.dirname(__file__), "data")

    # Inner helper that reads a CSV file, checks its primary ID column exists, and converts rows to dicts.
    def records(relative_path, id_column):
        frame = pd.read_csv(os.path.join(data_dir, relative_path))
        if id_column not in frame.columns:
            raise ValueError(f"{relative_path} must contain '{id_column}'.")
        return frame.to_dict("records")

    # Package all ten catalog tables into one JSON-serializable response dictionary.
    _CACHED_CATALOG = to_json_safe({
        "districts": ranker.districts.to_dict("records"),
        "destinations": destinations.to_dict("records"),
        "attractions": attractions.to_dict("records"),
        "activities": records("processed/activities.csv", "activity_id"),
        "food": records("processed/food.csv", "food_id"),
        "experiences": records("processed/local_experiences.csv", "experience_id"),
        "seasonality": records("processed/seasonality.csv", "seasonality_id"),
        "transportation": records("transport/transport.csv", "dotm_route_id"),
        "accommodations": records("accommodation/validated/hotels_validated.csv", "hotel_id"),
        "rooms": records("accommodation/validated/hotel_rooms_validated.csv", "room_id"),
    })
    return _CACHED_CATALOG


# Checks every required and optional field in an itinerary request payload and returns a clean, normalized dictionary.
def validate_payload(payload: Any) -> dict:
    # Reject non-dictionary JSON bodies and check that all mandatory trip inputs are present.
    if not isinstance(payload, dict):
        raise RequestValidationError("Request body must be a JSON object.")
    missing = [key for key in REQUIRED_FIELDS if key not in payload]
    if missing:
        raise RequestValidationError("Missing required fields: " + ", ".join(missing))
    # Validate text fields such as origin, destination, and travel season.
    for key in ("origin", "destination", "season"):
        if not isinstance(payload[key], str) or not payload[key].strip():
            raise RequestValidationError(f"{key} must be a non-empty string.")
    # Ensure user interests are provided as a non-empty list of non-blank strings.
    interests = payload["interests"]
    if not isinstance(interests, list) or not interests or any(
        not isinstance(value, str) or not value.strip() for value in interests
    ):
        raise RequestValidationError("interests must be a non-empty array of strings.")
    # Check integer bounds for trip days, traveler count, and top-K candidate count.
    for key, minimum, maximum in (
        ("number_of_days", 1, 30), ("travelers", 1, 20), ("top_k", 1, 100),
    ):
        value = payload.get(key, max(12, payload.get("number_of_days", 1) * 3) if key == "top_k" else None)
        if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
            raise RequestValidationError(f"{key} must be an integer from {minimum} to {maximum}.")
    # Check positive finite numeric values for budget, hotel price cap, distance limit, and preferred visit duration.
    for key in (
        "budget", "hotel_max_price_per_night",
        "max_distance_km", "preferred_duration_hours",
    ):
        value = payload.get(key, OPTIONAL_DEFAULTS.get(key))
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise RequestValidationError(f"{key} must be a finite number.")
        if key in ("budget", "hotel_max_price_per_night", "max_distance_km", "preferred_duration_hours") and value <= 0:
            raise RequestValidationError(f"{key} must be greater than zero.")
    # Ensure destination latitude and longitude are both provided together as valid numbers if either is given.
    coordinate_fields = ("user_latitude", "user_longitude")
    if any(payload.get(key) is not None for key in coordinate_fields):
        if not all(payload.get(key) is not None for key in coordinate_fields):
            raise RequestValidationError("user_latitude and user_longitude must be supplied together.")
        for key in coordinate_fields:
            value = payload[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise RequestValidationError(f"{key} must be a finite number.")
    # Ensure origin latitude and longitude are also supplied as a complete numeric pair when present.
    origin_coordinate_fields = ("origin_latitude", "origin_longitude")
    if any(payload.get(key) is not None for key in origin_coordinate_fields):
        if not all(payload.get(key) is not None for key in origin_coordinate_fields):
            raise RequestValidationError("origin_latitude and origin_longitude must be supplied together.")
        for key in origin_coordinate_fields:
            value = payload[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise RequestValidationError(f"{key} must be a finite number.")
    # Validate optional room count, public bus fare tier, and travel companion type.
    if "rooms" in payload and (isinstance(payload["rooms"], bool) or not isinstance(payload["rooms"], int) or payload["rooms"] < 1):
        raise RequestValidationError("rooms must be a positive integer.")
    if payload.get("fare_type", "normal") not in {"old", "normal", "deluxe", "super_deluxe"}:
        raise RequestValidationError("fare_type is unsupported.")
    if "travel_type" in payload and payload["travel_type"] is not None:
        if not isinstance(payload["travel_type"], str) or not payload["travel_type"].strip():
            raise RequestValidationError("travel_type must be a non-empty string.")

    # Merge defaults with user values and trim whitespace on strings before returning the clean request dict.
    normalized = {**OPTIONAL_DEFAULTS, **payload}
    if "top_k" not in payload:
        normalized["top_k"] = max(12, payload["number_of_days"] * 3)
    normalized["origin"] = payload["origin"].strip()
    normalized["destination"] = payload["destination"].strip()
    normalized["season"] = payload["season"].strip()
    normalized["interests"] = [interest.strip() for interest in interests]
    if isinstance(payload.get("travel_type"), str) and payload["travel_type"].strip():
        normalized["travel_type"] = payload["travel_type"].strip().lower()
    return normalized


# Recursively converts dataclasses, dates, numpy numbers, and NaN/Inf floats into plain JSON-safe Python values.
def to_json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    # Replace NaN or infinite floats with None so strict JSON serialization never crashes.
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
    # Convert numpy arrays and numpy scalar types to native Python lists and scalars.
    if hasattr(value, "tolist"):
        return to_json_safe(value.tolist())
    if hasattr(value, "item"):
        return to_json_safe(value.item())
    raise TypeError(f"Value of type {type(value).__name__} is not JSON serializable.")


# Validates user trip preferences, resolves destination coordinates, runs ItineraryService, and returns the itinerary dict.
def generate_itinerary(payload: dict, service_factory=None, ranker_factory=None) -> dict:
    request = validate_payload(payload)
    # If the user asked for an automatic destination suggestion, pick the highest-ranked destination first.
    if request["destination"].lower() in {"auto", "suggest", "any", "recommended"}:
        if ranker_factory is None:
            ranker_factory = _default_ranker
        from services.destination_scope import suggest_trained_destination
        ranker = ranker_factory()
        suggested = suggest_trained_destination(
            ranker,
            interests=request["interests"],
            season=request["season"],
            travel_type=request.get("travel_type"),
            origin=request["origin"],
        )
        request["destination"] = suggested["destination"]
        if request.get("user_latitude") is None or request.get("user_longitude") is None:
            if "latitude" in suggested and "longitude" in suggested:
                request["user_latitude"] = suggested["latitude"]
                request["user_longitude"] = suggested["longitude"]

    # Fill in missing destination coordinates from the trained catalog when the caller did not supply them.
    if request.get("user_latitude") is None or request.get("user_longitude") is None:
        if ranker_factory is None:
            ranker_factory = _default_ranker
        from services.destination_scope import destination_coordinates, validate_trained_destination
        ranker = ranker_factory()
        resolved = validate_trained_destination(ranker, request["destination"])
        coords = destination_coordinates(ranker, resolved)
        if not coords:
            raise RequestValidationError("Destination coordinates are unavailable in the trained catalog.")
        request["user_latitude"], request["user_longitude"] = coords
    # Instantiate ItineraryService and generate the complete transport, hotel, budget, and daily schedule plan.
    if service_factory is None:
        service_factory = _default_itinerary_service
    extra_kwargs = {}
    if "travel_type" in request and request["travel_type"] is not None:
        extra_kwargs["travel_type"] = request["travel_type"]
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
        origin_latitude=request.get("origin_latitude"),
        origin_longitude=request.get("origin_longitude"),
        rooms=request.get("rooms"),
        hotel_max_price_per_night=request["hotel_max_price_per_night"],
        max_distance_km=request["max_distance_km"],
        preferred_duration_hours=request["preferred_duration_hours"],
        top_k=request["top_k"],
        fare_type=request["fare_type"],
        **extra_kwargs,
    )
    # Convert the result to pure JSON types and verify it includes the expected final_itinerary object.
    safe_result = to_json_safe(result)
    if not isinstance(safe_result, dict) or not isinstance(safe_result.get("final_itinerary"), dict):
        raise TypeError("Itinerary service returned an invalid response shape.")
    return safe_result


# Routes an HTTP method and URL path to the matching handler and returns an (http_status_code, response_dict) tuple.
def dispatch(method: str, path: str, body: Any = None, service_factory=None, ranker_factory=None):
    clean_path = urlsplit(path).path or "/"
    # Health check endpoint: returns 200 OK when ML modules are installed, or 503 if dependencies are missing.
    if method == "GET" and clean_path in ("/", "/health"):
        missing = missing_runtime_dependencies()
        if missing:
            return 503, {
                "status": "degraded",
                "service": "smarttrip-itinerary",
                "missing_dependencies": missing,
                "install_command": ".\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt",
            }
        return 200, {"status": "ok", "service": "smarttrip-itinerary"}
    # Destination check endpoint: verifies whether a destination is supported or suggests one automatically.
    if method == "POST" and clean_path == "/validate-destination":
        try:
            return 200, validate_destination(body, ranker_factory=ranker_factory)
        except RequestValidationError as exc:
            return 422, {"error": str(exc)}
        except Exception as exc:
            from services.destination_scope import UnsupportedDestinationError
            if isinstance(exc, UnsupportedDestinationError):
                return 422, {"error": str(exc)}
            logger.exception("Destination validation failed")
            return 500, {"error": "Destination validation failed."}
    # Catalog endpoint: returns all cleaned districts, destinations, attractions, hotels, and bus routes.
    if method == "GET" and clean_path == "/catalog":
        try:
            return 200, get_catalog()
        except Exception:
            logger.exception("Travel catalog loading failed")
            return 500, {"error": "Travel catalog is unavailable."}
    # Return 404 Not Found for any route other than POST /generate-itinerary.
    if method != "POST" or clean_path != "/generate-itinerary":
        return 404, {"error": "Not found."}
    # Main itinerary generation endpoint: translates domain errors into clear 422 user-facing error messages.
    try:
        return 200, generate_itinerary(body, service_factory=service_factory, ranker_factory=ranker_factory)
    except RequestValidationError as exc:
        return 422, {"error": str(exc)}
    except (ValueError, RuntimeError) as exc:
        message = str(exc).lower()
        logger.warning("Itinerary request rejected: %s", exc)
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
        logger.exception("Itinerary generation failed")
        return 500, {"error": "Itinerary generation failed."}


# HTTP request handler class that reads incoming JSON requests and sends JSON responses via dispatch().
class ItineraryHandler(BaseHTTPRequestHandler):
    # Serializes a response dictionary to UTF-8 JSON bytes and writes HTTP status and headers to the client socket.
    def _respond(self, status: int, payload: dict, send_body: bool = True):
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if send_body:
            self.wfile.write(body)

    # Handles HTTP HEAD requests (used by cloud platform health probes such as Render).
    def do_HEAD(self):
        status, payload = dispatch("GET", self.path)
        self._respond(status, payload, send_body=False)

    # Handles HTTP GET requests such as /, /health, and /catalog.
    def do_GET(self):
        status, payload = dispatch("GET", self.path)
        self._respond(status, payload)

    # Parses the JSON request body and handles HTTP POST requests such as /validate-destination and /generate-itinerary.
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError):
            self._respond(400, {"error": "Request body must be valid JSON."})
            return
        status, payload = dispatch("POST", self.path, body)
        self._respond(status, payload)

    # Prints concise request access logs prefixed with [smarttrip-ai] to standard output.
    def log_message(self, format, *args):
        print("[smarttrip-ai] " + format % args, flush=True)


# Resolves the bind host and port, supporting both AI_AGENT_* variables and cloud platform PORT (e.g. Render).
def resolve_bind_address() -> tuple[str, int]:
    host = (os.getenv("AI_AGENT_HOST") or "0.0.0.0").strip()
    raw_port = (os.getenv("AI_AGENT_PORT") or os.getenv("PORT") or "8001").strip()
    return host, int(raw_port)


# Verifies runtime dependencies and starts the multi-threaded Smart Trip AI HTTP server loop.
def main():
    missing = missing_runtime_dependencies()
    if missing:
        raise SystemExit(
            "Missing AI service dependencies: " + ", ".join(missing) + ". "
            "From ai_agent run .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt, "
            "then .\\.venv\\Scripts\\python.exe -u -m http_service."
        )
    # Bind the server to the configured host and port and listen for requests until stopped.
    host, port = resolve_bind_address()
    server = ThreadingHTTPServer((host, port), ItineraryHandler)
    print(f"SmartTrip itinerary service listening on http://{host}:{port}", flush=True)
    threading.Thread(target=_default_itinerary_service, daemon=True).start()
    server.serve_forever()


# Launch the HTTP service when run directly with python -m http_service.
if __name__ == "__main__":
    main()
