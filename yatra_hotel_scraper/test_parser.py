import json
import requests

from scraper.parser import extract_hotel_data, extract_rooms


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/154.0.0.0 Safari/537.36"
    )
}


def main():
    with open(
        "output/hotel_urls.json",
        "r",
        encoding="utf-8"
    ) as file:
        urls = json.load(file)

    test_urls = urls

    print("=" * 80)
    print(f"TESTING {len(test_urls)} HOTELS")
    print("=" * 80)

    success = 0
    failed = 0

    for index, url in enumerate(test_urls, start=1):

        print()
        print(f"[{index}/{len(test_urls)}] {url}")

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

            hotel_name = hotel.get("hotel_name")
            hotel_id = hotel.get("hotel_id")
            image_count = hotel.get("image_count")
            amenities = hotel.get("amenities", [])

            if hotel_name and hotel_id:
                success += 1

                print(f"  STATUS:     SUCCESS")
                print(f"  NAME:       {hotel_name}")
                print(f"  ID:         {hotel_id}")
                print(f"  ROOMS:      {len(rooms)}")
                print(f"  IMAGES:     {image_count}")
                print(f"  AMENITIES:  {len(amenities)}")

            else:
                failed += 1

                print(f"  STATUS:     FAILED")
                print(f"  NAME:       {hotel_name}")
                print(f"  ID:         {hotel_id}")
                print(f"  ROOMS:      {len(rooms)}")

        except Exception as error:

            failed += 1

            print("  STATUS:     ERROR")
            print(f"  ERROR:      {error}")

    print()
    print("=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)
    print(f"Successful: {success}")
    print(f"Failed:     {failed}")
    print(f"Total:      {len(test_urls)}")
    print("=" * 80)


if __name__ == "__main__":
    main()