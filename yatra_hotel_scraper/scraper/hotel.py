import time

import requests

from scraper.parser import (
    extract_hotel_data,
    extract_rooms,
)


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/154.0.0.0 Safari/537.36"
    )
}


def scrape_hotel(
    url,
    retries=3,
    retry_delay=2
):
    """
    Scrape one hotel page with retry support.

    Returns:
        hotel, rooms

    If scraping fails:
        None, []
    """

    print(f"[HOTEL] {url}")

    for attempt in range(1, retries + 1):

        try:

            response = requests.get(
                url,
                headers=HEADERS,
                timeout=30
            )

            response.raise_for_status()

            html = response.text

            hotel = extract_hotel_data(
                html,
                url
            )

            rooms = extract_rooms(
                html,
                url
            )

            # Basic validation.
            if not hotel:
                raise ValueError(
                    "Parser returned no hotel object"
                )

            if not hotel.get("hotel_id"):
                raise ValueError(
                    "Hotel ID was not found"
                )

            if not hotel.get("hotel_name"):
                raise ValueError(
                    "Hotel name was not found"
                )

            print(
                f"[HOTEL] SUCCESS: "
                f"{hotel.get('hotel_name')} "
                f"| rooms={len(rooms)}"
            )

            return hotel, rooms

        except Exception as error:

            print(
                f"[HOTEL] Attempt "
                f"{attempt}/{retries} failed"
            )

            print(
                f"[HOTEL] Error: {error}"
            )

            if attempt < retries:

                sleep_time = retry_delay * attempt

                print(
                    f"[HOTEL] Retrying in "
                    f"{sleep_time}s..."
                )

                time.sleep(sleep_time)

    print(
        f"[HOTEL] FAILED AFTER {retries} ATTEMPTS: "
        f"{url}"
    )

    return None, []