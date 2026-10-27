import csv
import json
from pathlib import Path
from unittest.mock import patch

from scraper.parser import extract_hotel_data
from scraper.storage import HOTEL_COLUMNS, append_csv


def test_append_csv_migrates_existing_header_before_adding_photo_urls(tmp_path):
    path = Path(tmp_path) / "hotels.csv"
    old_columns = [column for column in HOTEL_COLUMNS if column != "image_urls"]
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=old_columns)
        writer.writeheader()
        writer.writerow({"hotel_id": "old-hotel", "hotel_name": "Old Hotel"})

    with patch("scraper.storage.OUTPUT_DIR", str(tmp_path)):
        append_csv(
            "hotels.csv",
            {"hotel_id": "new-hotel", "hotel_name": "New Hotel", "image_urls": ["https://example.test/hotel.jpg"]},
            HOTEL_COLUMNS,
        )

    with path.open("r", newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    assert rows[0]["image_urls"] == ""
    assert rows[1]["image_urls"] == "['https://example.test/hotel.jpg']"


def test_hotel_parser_preserves_http_image_urls():
    hotel = {
        "id": "hotel-1",
        "name": "Lake Hotel",
        "images": [
            {"url": "https://example.test/one.jpg"},
            {"src": "https://example.test/two.jpg"},
            "https://example.test/one.jpg",
        ],
    }
    parsed = extract_hotel_data(f'"initialHotel":{json.dumps(hotel)}', "https://example.test/hotel")
    assert parsed["image_urls"] == [
        "https://example.test/one.jpg",
        "https://example.test/two.jpg",
    ]
