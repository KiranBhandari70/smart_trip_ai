"""
SmartTrip AI
Accommodation Pricing Integration

Source:
Booking.com Demand API

Important:
- Never generates accommodation prices.
- Uses prices returned by the API.
- Preserves base/book/total pricing.
- Stores extra charges separately.
"""

import os
from typing import Any, Dict, List, Optional

import requests


class AccommodationAPIClient:

    BASE_URL = "https://demandapi.booking.com/3.2"

    def __init__(
        self,
        api_key: Optional[str] = None,
        affiliate_id: Optional[str] = None,
        timeout: int = 30,
    ):
        self.api_key = (
            api_key
            or os.getenv("BOOKING_API_KEY")
        )

        self.affiliate_id = (
            affiliate_id
            or os.getenv("BOOKING_AFFILIATE_ID")
        )

        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(
            self.api_key
            and self.affiliate_id
        )

    def _headers(self) -> Dict[str, str]:
        if not self.configured:
            return {}

        return {
            "Authorization": (
                f"Bearer {self.api_key}"
            ),
            "X-Affiliate-Id": str(
                self.affiliate_id
            ),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def search(
        self,
        city_id: int,
        checkin: str,
        checkout: str,
        adults: int,
        rooms: int = 1,
        country: str = "np",
        platform: str = "mobile",
        rows: int = 20,
    ) -> Dict[str, Any]:

        if not self.configured:
            return {
                "success": False,
                "available": False,
                "reason": (
                    "BOOKING_API_KEY and "
                    "BOOKING_AFFILIATE_ID are not configured."
                ),
                "data": [],
            }

        payload = {
            "city": city_id,

            "booker": {
                "country": country.lower(),
                "platform": platform,
            },

            "checkin": checkin,
            "checkout": checkout,

            "guests": {
                "number_of_adults": adults,
                "number_of_rooms": rooms,
            },

            "extras": [
                "products",
                "extra_charges",
            ],

            "rows": rows,
        }

        try:
            response = requests.post(
                f"{self.BASE_URL}/accommodations/search",
                headers=self._headers(),
                json=payload,
                timeout=self.timeout,
            )

            response.raise_for_status()

            body = response.json()

            return {
                "success": True,
                "available": True,
                "data": body.get("data", []),
                "request_id": body.get("request_id"),
                "metadata": body.get("metadata", {}),
            }

        except requests.RequestException as exc:

            return {
                "success": False,
                "available": False,
                "reason": str(exc),
                "data": [],
            }

    # ------------------------------------------------------------
    # Normalize API result
    # ------------------------------------------------------------

    def normalize_property(
        self,
        property_data: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:

        property_id = property_data.get("id")

        if property_id is None:
            return None

        name = (
            property_data.get("name")
            or property_data.get("accommodation", {}).get("name")
            or "Unknown accommodation"
        )

        products = property_data.get(
            "products",
            [],
        )

        if not products:
            return None

        product = products[0]

        price = product.get(
            "price",
            {},
        )

        currency = (
            price.get("currency")
            or "UNKNOWN"
        )

        base = self._number(
            price.get("base")
        )

        book = self._number(
            price.get("book")
        )

        total = self._number(
            price.get("total")
        )

        # Booking may return a structured
        # price object depending on endpoint/version.
        if isinstance(book, dict):
            book = self._extract_nested_price(
                book
            )

        if isinstance(total, dict):
            total = self._extract_nested_price(
                total
            )

        if isinstance(base, dict):
            base = self._extract_nested_price(
                base
            )

        if (
            base is None
            and book is None
            and total is None
        ):
            return None

        return {
            "accommodation_id": str(
                property_id
            ),

            "name": str(name),

            "price_base": base,
            "price_book": book,
            "price_total": total,

            "currency": currency,

            "extra_charges": price.get(
                "extra_charges",
                {},
            ),

            "source": (
                "Booking.com Demand API"
            ),

            "source_type": "live_api",

            "confidence": 0.95,
        }

    # ------------------------------------------------------------
    # Normalize all properties
    # ------------------------------------------------------------

    def normalize_results(
        self,
        results: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:

        normalized = []

        for item in results:

            property_data = self.normalize_property(
                item
            )

            if property_data is not None:
                normalized.append(
                    property_data
                )

        return normalized

    # ------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------

    @staticmethod
    def _number(
        value: Any,
    ) -> Optional[Any]:

        if value is None:
            return None

        if isinstance(
            value,
            (int, float),
        ):
            return float(value)

        return value

    @staticmethod
    def _extract_nested_price(
        value: Dict[str, Any],
    ) -> Optional[float]:

        for key in (
            "value",
            "amount",
            "accommodation_currency",
            "booker_currency",
        ):

            candidate = value.get(key)

            if isinstance(
                candidate,
                (int, float),
            ):
                return float(candidate)

        return None