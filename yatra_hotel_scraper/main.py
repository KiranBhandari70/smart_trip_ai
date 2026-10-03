import os
import json
import time
from datetime import datetime

import pandas as pd
from tqdm import tqdm

from scraper.directory import (
    collect_hotel_urls
)

from scraper.hotel import (
    scrape_hotel
)


OUTPUT_DIR = "output"


def save_json(data, filename):

    path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )


def main():

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    print("=" * 60)
    print("YATRA FOR FUN HOTEL SCRAPER")
    print("=" * 60)

    # ---------------------------------------------------------
    # CONFIGURATION
    # ---------------------------------------------------------

    TEST_MODE = False

    if TEST_MODE:
        MAX_PAGES = 1
    else:
        MAX_PAGES = 12

    print(
        f"\nMODE: "
        f"{'TEST' if TEST_MODE else 'FULL'}"
    )

    print(
        f"PAGES: {MAX_PAGES}"
    )

    # ---------------------------------------------------------
    # STEP 1
    # COLLECT HOTEL URLS
    # ---------------------------------------------------------

    print(
        "\n[1/3] Collecting hotel URLs..."
    )

    hotel_urls = collect_hotel_urls(
        max_pages=MAX_PAGES
    )

    print(
        f"\nCollected {len(hotel_urls)} "
        f"unique hotel URLs."
    )

    save_json(
        hotel_urls,
        "hotel_urls.json"
    )

    # ---------------------------------------------------------
    # STEP 2
    # SCRAPE HOTELS
    # ---------------------------------------------------------

    print(
        "\n[2/3] Scraping hotel details..."
    )

    hotels = []
    rooms = []

    scraped_at = datetime.now().isoformat()

    for index, url in enumerate(
        tqdm(
            hotel_urls,
            desc="Hotels"
        ),
        start=1
    ):

        print(
            f"\n[{index}/{len(hotel_urls)}]"
        )

        hotel, hotel_rooms = scrape_hotel(
            url
        )

        if hotel:

            hotel["scraped_at"] = scraped_at

            hotels.append(
                hotel
            )

        for room in hotel_rooms:

            room["scraped_at"] = scraped_at

            rooms.append(
                room
            )

        time.sleep(1)

    # ---------------------------------------------------------
    # STEP 3
    # SAVE DATA
    # ---------------------------------------------------------

    print(
        "\n[3/3] Saving data..."
    )

    # Hotels
    hotels_df = pd.DataFrame(
        hotels
    )

    hotels_df.to_csv(
        os.path.join(
            OUTPUT_DIR,
            "hotels.csv"
        ),
        index=False,
        encoding="utf-8-sig"
    )

    # Rooms
    rooms_df = pd.DataFrame(
        rooms
    )

    rooms_df.to_csv(
        os.path.join(
            OUTPUT_DIR,
            "hotel_rooms.csv"
        ),
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 60)
    print("SCRAPING COMPLETE")
    print("=" * 60)

    print(
        f"Hotels scraped: {len(hotels)}"
    )

    print(
        f"Rooms scraped: {len(rooms)}"
    )

    print(
        "\nFiles created:"
    )

    print(
        "  output/hotel_urls.json"
    )

    print(
        "  output/hotels.csv"
    )

    print(
        "  output/hotel_rooms.csv"
    )


if __name__ == "__main__":
    main()