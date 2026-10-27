"""Optional Google Routes API client. It never fabricates route results."""

import os
from typing import Any
import requests


class GoogleRoutesClient:
    ENDPOINT = "https://routes.googleapis.com/directions/v2:computeRoutes"
    FIELD_MASK = (
        "routes.distanceMeters,routes.duration,routes.legs.steps.transitDetails,"
        "routes.legs.steps.startLocation,routes.legs.steps.endLocation,"
        "routes.travelAdvisory.transitFare,routes.localizedValues.transitFare"
    )

    def __init__(self, api_key=None, timeout=15, session=None):
        self.api_key = api_key or os.getenv("GOOGLE_MAPS_API_KEY")
        self.timeout = timeout
        self.session = session or requests

    @property
    def configured(self):
        return bool(self.api_key)

    def compute_route(self, origin: dict[str, Any], destination: dict[str, Any], travel_mode="DRIVE"):
        if not self.configured:
            return {"available": False, "reason": "GOOGLE_MAPS_API_KEY is not configured.", "routes": []}
        if travel_mode not in {"DRIVE", "WALK", "BICYCLE", "TWO_WHEELER", "TRANSIT"}:
            raise ValueError("Unsupported Google Routes travel mode.")
        def waypoint(value):
            if "address" in value:
                return {"address": value["address"]}
            return {"location": {"latLng": value}}

        payload = {
            "origin": waypoint(origin),
            "destination": waypoint(destination),
            "travelMode": travel_mode,
            "computeAlternativeRoutes": True,
        }
        try:
            response = self.session.post(self.ENDPOINT,
                headers={"X-Goog-Api-Key": self.api_key, "X-Goog-FieldMask": self.FIELD_MASK, "Content-Type": "application/json"},
                json=payload, timeout=self.timeout)
            response.raise_for_status()
            return {"available": True, "routes": response.json().get("routes", []), "source": "Google Routes API"}
        except requests.RequestException as exc:
            return {"available": False, "reason": str(exc), "routes": []}
