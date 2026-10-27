import json
import re


def clean_text(value):
    """Normalize whitespace and return None for empty values."""
    if value is None:
        return None

    value = str(value)
    value = re.sub(r"\s+", " ", value).strip()

    return value if value else None


def parse_number(value):
    """Convert numeric strings such as '3500.00' into int/float."""
    if value is None:
        return None

    try:
        number = float(str(value).replace(",", "").strip())

        if number.is_integer():
            return int(number)

        return number

    except (ValueError, TypeError):
        return None


def extract_initial_hotel(html):
    """
    Extract the `initialHotel` object from the Next.js
    React Server Components payload.

    Yatra For Fun stores the hotel object inside an RSC
    script where the JSON is escaped inside a JavaScript
    string.

    Example raw HTML:

        \\"initialHotel\\":{\\"id\\":\\"...\\", ...}

    We first decode the outer RSC string and then parse
    the actual JSON object.
    """

    # ---------------------------------------------------------
    # METHOD 1
    # Decode Next.js RSC script payloads
    # ---------------------------------------------------------

    script_pattern = re.compile(
        r"self\.__next_f\.push\(\[1,(.*)\]\)",
        re.DOTALL
    )

    scripts = re.findall(
        r"<script[^>]*>(.*?)</script>",
        html,
        re.DOTALL | re.IGNORECASE
    )

    for script in scripts:

        if "initialHotel" not in script:
            continue

        # The RSC payload normally looks like:
        #
        # self.__next_f.push([1,"....escaped content...."])
        #
        marker = "self.__next_f.push([1,"

        start = script.find(marker)

        if start == -1:
            continue

        payload_start = start + len(marker)

        try:
            # JSON decoder can correctly decode the quoted
            # JavaScript string, including escaped quotes.
            decoder = json.JSONDecoder()

            decoded_string, _ = decoder.raw_decode(
                script[payload_start:].strip()
            )

        except Exception:
            continue

        if not isinstance(decoded_string, str):
            continue

        # -----------------------------------------------------
        # Find initialHotel inside the decoded RSC content
        # -----------------------------------------------------

        marker = '"initialHotel":'

        hotel_start = decoded_string.find(marker)

        if hotel_start == -1:
            continue

        object_start = decoded_string.find(
            "{",
            hotel_start + len(marker)
        )

        if object_start == -1:
            continue

        # -----------------------------------------------------
        # Parse the JSON object directly
        # -----------------------------------------------------

        try:
            hotel, _ = decoder.raw_decode(
                decoded_string[object_start:]
            )

            if isinstance(hotel, dict):
                return hotel

        except json.JSONDecodeError:
            pass

    # ---------------------------------------------------------
    # METHOD 2
    # Fallback for already-unescaped HTML
    # ---------------------------------------------------------

    marker = '"initialHotel":'

    start = html.find(marker)

    if start != -1:

        object_start = html.find(
            "{",
            start + len(marker)
        )

        if object_start != -1:

            try:
                decoder = json.JSONDecoder()

                hotel, _ = decoder.raw_decode(
                    html[object_start:]
                )

                if isinstance(hotel, dict):
                    return hotel

            except json.JSONDecodeError:
                pass

    return None


def extract_hotel_data(html, url):
    """
    Extract hotel-level information from a Yatra For Fun
    hotel detail page.
    """

    hotel = extract_initial_hotel(html)

    # ---------------------------------------------------------
    # Return a consistent empty structure if extraction fails
    # ---------------------------------------------------------

    if not hotel:

        return {
            "hotel_url": url,
            "hotel_id": None,
            "hotel_name": None,
            "slug": None,
            "star_rating": None,
            "city": None,
            "country": None,
            "address": None,
            "description": None,
            "latitude": None,
            "longitude": None,
            "check_in": None,
            "check_out": None,
            "total_rooms": None,
            "phone": None,
            "email": None,
            "review_count": None,
            "review_rating": None,
            "amenities": [],
            "nearby_places": [],
            "image_urls": [],
            "image_count": None,
        }

    amenities = hotel.get("amenities") or []
    nearby_places = hotel.get("nearbyLandmarks") or []
    images = hotel.get("images") or []
    image_urls = []
    for image in images:
        candidate = image if isinstance(image, str) else next(
            (image.get(key) for key in ("url", "src", "imageUrl", "image_url") if image.get(key)),
            None,
        ) if isinstance(image, dict) else None
        if isinstance(candidate, str) and candidate.startswith(("https://", "http://")):
            image_urls.append(candidate)

    return {
        "hotel_url": url,

        "hotel_id": hotel.get("id"),

        "hotel_name": clean_text(
            hotel.get("name")
        ),

        "slug": clean_text(
            hotel.get("slug")
        ),

        "star_rating": parse_number(
            hotel.get("starRating")
        ),

        "city": clean_text(
            hotel.get("city")
        ),

        "country": clean_text(
            hotel.get("country")
        ),

        "address": clean_text(
            hotel.get("address")
        ),

        "description": clean_text(
            hotel.get("description")
        ),

        "latitude": parse_number(
            hotel.get("latitude")
        ),

        "longitude": parse_number(
            hotel.get("longitude")
        ),

        "check_in": clean_text(
            hotel.get("checkInTime")
        ),

        "check_out": clean_text(
            hotel.get("checkOutTime")
        ),

        "total_rooms": hotel.get("totalRooms"),

        "phone": clean_text(
            hotel.get("contactPhone")
        ),

        "email": clean_text(
            hotel.get("contactEmail")
        ),

        "review_count": hotel.get("totalReviews"),

        "review_rating": parse_number(
            hotel.get("averageRating")
        ),

        "amenities": [
            clean_text(item)
            for item in amenities
            if clean_text(item)
        ],

        "nearby_places": [
            clean_text(item)
            for item in nearby_places
            if clean_text(item)
        ],

        "image_urls": list(dict.fromkeys(image_urls)),

        "image_count": len(images),
    }


def extract_rooms(html, url):
    """
    Extract all room types belonging to the hotel.
    """

    hotel = extract_initial_hotel(html)

    if not hotel:
        return []

    rooms = hotel.get("rooms") or []

    results = []

    for room in rooms:

        if not isinstance(room, dict):
            continue

        room_amenities = room.get("amenities") or []

        results.append(
            {
                "hotel_url": url,

                "hotel_id": hotel.get("id"),

                "room_id": room.get("id"),

                "room_name": clean_text(
                    room.get("roomType")
                ),

                "capacity": room.get("maxOccupancy"),

                "bed_type": clean_text(
                    room.get("bedType")
                ),

                "view": clean_text(
                    room.get("view")
                ),

                "price_npr": parse_number(
                    room.get("basePrice")
                ),

                "currency": clean_text(
                    room.get("currency")
                ),

                "price_period": "per night",

                "tax_status": "before taxes",

                "quantity": room.get("quantity"),

                "amenities": [
                    clean_text(item)
                    for item in room_amenities
                    if clean_text(item)
                ],

                "availability": (
                    "active"
                    if (
                        room.get("isActive") is True
                        and room.get("status") == "active"
                    )
                    else "inactive"
                ),
            }
        )

    return results
