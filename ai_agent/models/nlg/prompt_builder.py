"""Build grounded, concise itinerary narration prompts."""

import json


class PromptBuilder:
    SYSTEM_PROMPT = (
        "You are SmartTrip's travel-writing assistant. Describe only details "
        "supported by the supplied itinerary and catalog. Do not invent prices, "
        "opening hours, transport schedules, or attraction facts."
    )

    def build(self, itinerary, catalog=None, user_request=None):
        context = {"itinerary": itinerary, "catalog": catalog or {}, "request": user_request or ""}
        return self.SYSTEM_PROMPT + "\n\nWrite a clear traveler-friendly summary from this JSON context:\n" + json.dumps(context, ensure_ascii=False, default=str)
