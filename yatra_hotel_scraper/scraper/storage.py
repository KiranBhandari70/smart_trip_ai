import csv
import json
import os


OUTPUT_DIR = "output"


HOTEL_COLUMNS = [
    "hotel_url",
    "hotel_id",
    "hotel_name",
    "slug",
    "star_rating",
    "city",
    "country",
    "address",
    "description",
    "latitude",
    "longitude",
    "check_in",
    "check_out",
    "total_rooms",
    "phone",
    "email",
    "review_count",
    "review_rating",
    "amenities",
    "nearby_places",
    "image_urls",
    "image_count",
    "scraped_at",
]


ROOM_COLUMNS = [
    "hotel_url",
    "hotel_id",
    "room_id",
    "room_name",
    "capacity",
    "bed_type",
    "view",
    "price_npr",
    "currency",
    "price_period",
    "tax_status",
    "quantity",
    "amenities",
    "availability",
    "scraped_at",
]


def ensure_output_dir():
    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )


def save_json(data, filename):
    ensure_output_dir()

    path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    temp_path = f"{path}.tmp"

    with open(
        temp_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )

    os.replace(
        temp_path,
        path
    )


def load_json(filename, default=None):

    ensure_output_dir()

    path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    if not os.path.exists(path):
        return default

    try:

        with open(
            path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except (
        json.JSONDecodeError,
        OSError
    ):

        return default


def append_csv(
    filename,
    row,
    columns
):
    """
    Append one row safely.

    The header is written automatically
    when the file does not exist.
    """

    ensure_output_dir()

    path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    file_exists = os.path.exists(path)
    existing_columns = []
    existing_rows = []

    if file_exists:
        with open(path, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            existing_columns = reader.fieldnames or []
            if existing_columns != columns:
                existing_rows = list(reader)

    if file_exists and existing_columns != columns:
        migrated_columns = list(dict.fromkeys(existing_columns + columns))
        temp_path = f"{path}.tmp"
        with open(temp_path, "w", newline="", encoding="utf-8-sig") as migrated:
            writer = csv.DictWriter(migrated, fieldnames=migrated_columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(existing_rows)
        os.replace(temp_path, path)
        columns = migrated_columns

    with open(
        path,
        "a",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            extrasaction="ignore"
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(row)


def rewrite_csv(
    filename,
    rows,
    columns
):
    """
    Rewrite an entire CSV atomically.
    Useful for cleanup/recovery.
    """

    ensure_output_dir()

    path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    temp_path = f"{path}.tmp"

    with open(
        temp_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            extrasaction="ignore"
        )

        writer.writeheader()

        writer.writerows(rows)

    os.replace(
        temp_path,
        path
    )
