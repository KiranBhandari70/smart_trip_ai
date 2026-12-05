# Client wrapper for calling the external Google Routes API in Smart Trip AI.
# It requests driving, walking, cycling, or transit directions and returns route distances, durations, and fares.

import os
from typing import Any
import requests


# Helper class that manages API credentials and sends route calculation requests to Google Routes API v2.
class GoogleRoutesClient:
    # Official Google Routes API endpoint and response field mask to request only needed route details.
    ENDPOINT = "https://routes.googleapis.com/directions/v2:computeRoutes"
    FIELD_MASK = (
        "routes.distanceMeters,routes.duration,routes.legs.steps.transitDetails,"
        "routes.legs.steps.startLocation,routes.legs.steps.endLocation,"
        "routes.travelAdvisory.transitFare,routes.localizedValues.transitFare"
    )

    # Sets up the client with an optional API key, request timeout in seconds, and HTTP session object.
    def __init__(self, api_key=None, timeout=15, session=None):
        # Fall back to the GOOGLE_MAPS_API_KEY environment variable when no key is passed directly.
        self.api_key = api_key or os.getenv("GOOGLE_MAPS_API_KEY")
        self.timeout = timeout
        self.session = session or requests

    # Returns True if a non-empty Google Maps API key is available, or False otherwise.
    @property
    def configured(self):
        return bool(self.api_key)

    # Takes origin and destination dicts plus a travel mode, calls Google Routes, and returns a route result dict.
    def compute_route(self, origin: dict[str, Any], destination: dict[str, Any], travel_mode="DRIVE"):
        # Return a safe fallback dictionary right away when no API key is configured.
        if not self.configured:
            return {"available": False, "reason": "GOOGLE_MAPS_API_KEY is not configured.", "routes": []}
        # Ensure the caller requested one of the travel modes supported by Google Routes.
        if travel_mode not in {"DRIVE", "WALK", "BICYCLE", "TWO_WHEELER", "TRANSIT"}:
            raise ValueError("Unsupported Google Routes travel mode.")
        # Converts an address dict or lat-lng coordinate dict into Google's expected waypoint structure.
        def waypoint(value):
            if "address" in value:
                return {"address": value["address"]}
            return {"location": {"latLng": value}}

        # Build the JSON request body asking Google for primary and alternative routes.
        payload = {
            "origin": waypoint(origin),
            "destination": waypoint(destination),
            "travelMode": travel_mode,
            "computeAlternativeRoutes": True,
        }
        # Send the POST request to Google Routes and handle network or HTTP errors gracefully.
        try:
            response = self.session.post(self.ENDPOINT,
                headers={"X-Goog-Api-Key": self.api_key, "X-Goog-FieldMask": self.FIELD_MASK, "Content-Type": "application/json"},
                json=payload, timeout=self.timeout)
            response.raise_for_status()
            return {"available": True, "routes": response.json().get("routes", []), "source": "Google Routes API"}
        except requests.RequestException as exc:
            # Return an unavailable status with the error message instead of crashing the itinerary pipeline.
            return {"available": False, "reason": str(exc), "routes": []}
