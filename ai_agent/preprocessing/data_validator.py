# Validation and cleaning module for Smart Trip AI's scraped hotel and hotel room datasets.
# It checks schemas, coordinates, ratings, prices, list fields, and timestamps, then saves validated CSVs and issue reports.

import os
import ast
import re
import pandas as pd


# Validator class that inspects hotels.csv and hotel_rooms.csv, logs data quality issues, and writes clean validated files.
class AccommodationDataValidator:

    # Required column names that must exist in the raw hotels.csv table.
    REQUIRED_HOTEL_COLUMNS = [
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
        "image_count",
        "scraped_at",
    ]

    # Required column names that must exist in the raw hotel_rooms.csv table.
    REQUIRED_ROOM_COLUMNS = [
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

    # Sets up accommodation input file paths and creates the validated output directory if needed.
    def __init__(self, data_dir=None):

        # Default to ai_agent/data/accommodation when no custom data directory is passed.
        current_dir = os.path.dirname(os.path.abspath(__file__))
        ai_agent_dir = os.path.abspath(
            os.path.join(current_dir, "..")
        )

        if data_dir is None:
            data_dir = os.path.join(
                ai_agent_dir,
                "data",
                "accommodation"
            )

        self.data_dir = data_dir

        self.hotels_file = os.path.join(
            self.data_dir,
            "hotels.csv"
        )

        self.rooms_file = os.path.join(
            self.data_dir,
            "hotel_rooms.csv"
        )

        self.output_dir = os.path.join(
            self.data_dir,
            "validated"
        )

        os.makedirs(self.output_dir, exist_ok=True)


    # Returns True when a cell value is None, pandas NaN, or an empty/whitespace-only string.
    @staticmethod
    def is_missing(value):

        if value is None:
            return True

        if pd.isna(value):
            return True

        if isinstance(value, str):
            return value.strip() == ""

        return False

    # Safely parses a stringified Python list (such as amenities) and returns a clean list of non-empty strings.
    @staticmethod
    def parse_list(value):

        if AccommodationDataValidator.is_missing(value):
            return []

        if isinstance(value, list):
            return value

        # Use ast.literal_eval to safely convert string representations like "['WiFi', 'Parking']" into Python lists.
        try:
            parsed = ast.literal_eval(str(value))

            if isinstance(parsed, list):
                return [
                    str(item).strip()
                    for item in parsed
                    if str(item).strip()
                ]

        except Exception:
            pass

        return []

    # Strips HTML tags, decodes common HTML entities, collapses whitespace, and returns plain cleaned text.
    @staticmethod
    def clean_text(value):

        if AccommodationDataValidator.is_missing(value):
            return ""

        value = str(value)

        # Remove embedded HTML markup tags and decode escaped HTML character entities.
        value = re.sub(
            r"<[^>]+>",
            " ",
            value
        )

        value = (
            value
            .replace("&amp;", "&")
            .replace("&nbsp;", " ")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
        )

        value = re.sub(
            r"\s+",
            " ",
            value
        )

        return value.strip()


    # Checks that hotels.csv and hotel_rooms.csv exist, loads both CSVs into DataFrames, and returns them as a tuple.
    def load_data(self):

        print("\n" + "=" * 70)
        print("SMARTTRIP ACCOMMODATION DATA VALIDATION")
        print("=" * 70)

        if not os.path.exists(self.hotels_file):
            raise FileNotFoundError(
                f"Hotels file not found:\n{self.hotels_file}"
            )

        if not os.path.exists(self.rooms_file):
            raise FileNotFoundError(
                f"Rooms file not found:\n{self.rooms_file}"
            )

        hotels = pd.read_csv(
            self.hotels_file,
            low_memory=False
        )

        rooms = pd.read_csv(
            self.rooms_file,
            low_memory=False
        )

        print(f"\nHotels loaded : {len(hotels)}")
        print(f"Rooms loaded  : {len(rooms)}")

        return hotels, rooms


    # Compares a DataFrame's columns against required_columns, prints any missing headers, and returns the missing list.
    def validate_columns(
        self,
        df,
        required_columns,
        dataset_name
    ):

        print(f"\n[{dataset_name}] COLUMN VALIDATION")

        missing = [
            column
            for column in required_columns
            if column not in df.columns
        ]

        if missing:

            print("Missing columns:")

            for column in missing:
                print(f"  - {column}")

        else:
            print("All required columns present.")

        return missing


    # Audits hotel IDs, coordinates, star/review ratings, descriptions, and vehicle-listing keywords, returning (hotels, issue_df).
    def validate_hotels(self, hotels):

        issues = []

        print("\n[HOTELS] VALIDATION")

        # Count missing or duplicate hotel IDs and duplicate hotel listing URLs.
        missing_ids = hotels["hotel_id"].isna().sum()

        print(
            f"Missing hotel IDs : {missing_ids}"
        )

        duplicate_ids = (
            hotels["hotel_id"]
            .duplicated(keep=False)
            .sum()
        )

        print(
            f"Duplicate hotel IDs : {duplicate_ids}"
        )

        duplicate_urls = (
            hotels["hotel_url"]
            .duplicated(keep=False)
            .sum()
        )

        print(
            f"Duplicate hotel URLs : {duplicate_urls}"
        )

        # Convert latitude and longitude to numbers and flag coordinates outside valid Earth bounds.
        hotels["latitude"] = pd.to_numeric(
            hotels["latitude"],
            errors="coerce"
        )

        hotels["longitude"] = pd.to_numeric(
            hotels["longitude"],
            errors="coerce"
        )

        invalid_coordinates = (
            hotels["latitude"].isna()
            | hotels["longitude"].isna()
            | ~hotels["latitude"].between(-90, 90)
            | ~hotels["longitude"].between(-180, 180)
        )

        print(
            f"Invalid coordinates : {invalid_coordinates.sum()}"
        )

        # Check that hotel star ratings fall between 0 and 5 stars and review ratings fall between 0 and 10.
        hotels["star_rating"] = pd.to_numeric(
            hotels["star_rating"],
            errors="coerce"
        )

        invalid_stars = (
            hotels["star_rating"].notna()
            & (
                (hotels["star_rating"] < 0)
                | (hotels["star_rating"] > 5)
            )
        )

        print(
            f"Invalid star ratings : {invalid_stars.sum()}"
        )

        hotels["review_count"] = pd.to_numeric(
            hotels["review_count"],
            errors="coerce"
        )

        hotels["review_rating"] = pd.to_numeric(
            hotels["review_rating"],
            errors="coerce"
        )

        invalid_review_rating = (
            hotels["review_rating"].notna()
            & (
                (hotels["review_rating"] < 0)
                | (hotels["review_rating"] > 10)
            )
        )

        print(
            f"Invalid review ratings : "
            f"{invalid_review_rating.sum()}"
        )

        # Detect numeric-only descriptions, blank names, non-Nepal records, and zero room counts.
        suspicious_description = hotels[
            "description"
        ].fillna("").astype(str).str.strip().str.match(
            r"^\$?\d+(\.\d+)?$"
        )

        print(
            f"Suspicious descriptions : "
            f"{suspicious_description.sum()}"
        )

        missing_names = (
            hotels["hotel_name"]
            .fillna("")
            .astype(str)
            .str.strip()
            .eq("")
        )

        print(
            f"Missing hotel names : "
            f"{missing_names.sum()}"
        )

        non_nepal = (
            hotels["country"]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.lower()
            .ne("nepal")
        )

        print(
            f"Non-Nepal country records : "
            f"{non_nepal.sum()}"
        )

        hotels["total_rooms"] = pd.to_numeric(
            hotels["total_rooms"],
            errors="coerce"
        )

        zero_total_rooms = (
            hotels["total_rooms"]
            .fillna(0)
            .eq(0)
        )

        print(
            f"Unknown/zero total_rooms : "
            f"{zero_total_rooms.sum()}"
        )

        # Flag scraped listings whose names look like vehicle rentals rather than real hotels or lodges.
        suspicious_keywords = [
            "micro van",
            "bus",
            "vehicle",
            "car rental",
            "taxi",
            "transport"
        ]

        suspicious_names = (
            hotels["hotel_name"]
            .fillna("")
            .astype(str)
            .str.lower()
            .apply(
                lambda value:
                any(
                    keyword in value
                    for keyword in suspicious_keywords
                )
            )
        )

        print(
            f"Potential non-accommodation listings : "
            f"{suspicious_names.sum()}"
        )

        # Walk through each hotel row and record per-hotel validation issue tags for the audit CSV.
        for index, row in hotels.iterrows():

            row_issues = []

            if self.is_missing(row["hotel_id"]):
                row_issues.append(
                    "missing_hotel_id"
                )

            if self.is_missing(row["hotel_name"]):
                row_issues.append(
                    "missing_hotel_name"
                )

            lat = row["latitude"]
            lon = row["longitude"]

            if (
                pd.isna(lat)
                or pd.isna(lon)
                or not (-90 <= lat <= 90)
                or not (-180 <= lon <= 180)
            ):
                row_issues.append(
                    "invalid_coordinates"
                )

            star = row["star_rating"]

            if (
                not pd.isna(star)
                and not (0 <= star <= 5)
            ):
                row_issues.append(
                    "invalid_star_rating"
                )

            if suspicious_description.iloc[index]:
                row_issues.append(
                    "suspicious_description"
                )

            if suspicious_names.iloc[index]:
                row_issues.append(
                    "potential_non_accommodation"
                )

            if row_issues:

                issues.append({
                    "hotel_id": row["hotel_id"],
                    "hotel_name": row["hotel_name"],
                    "issues": "|".join(row_issues)
                })

        issue_df = pd.DataFrame(issues)

        return hotels, issue_df


    # Validates room IDs, parent hotel foreign keys, nightly NPR prices, capacities, and availability, returning (rooms, issue_df).
    def validate_rooms(
        self,
        rooms,
        hotels
    ):

        issues = []

        print("\n[ROOMS] VALIDATION")

        # Convert guest capacity, NPR price, and room quantity columns to numeric types.
        rooms["capacity"] = pd.to_numeric(
            rooms["capacity"],
            errors="coerce"
        )

        rooms["price_npr"] = pd.to_numeric(
            rooms["price_npr"],
            errors="coerce"
        )

        rooms["quantity"] = pd.to_numeric(
            rooms["quantity"],
            errors="coerce"
        )

        # Check for missing or duplicate room IDs and orphan rooms whose hotel_id is missing from hotels.csv.
        missing_room_ids = (
            rooms["room_id"].isna().sum()
        )

        print(
            f"Missing room IDs : "
            f"{missing_room_ids}"
        )

        duplicate_room_ids = (
            rooms["room_id"]
            .duplicated(keep=False)
            .sum()
        )

        print(
            f"Duplicate room IDs : "
            f"{duplicate_room_ids}"
        )

        missing_hotel_ids = (
            rooms["hotel_id"].isna().sum()
        )

        print(
            f"Missing hotel IDs : "
            f"{missing_hotel_ids}"
        )

        known_hotel_ids = set(
            hotels["hotel_id"]
            .dropna()
            .astype(str)
        )

        orphan_rooms = (
            ~rooms["hotel_id"]
            .astype(str)
            .isin(known_hotel_ids)
        )

        print(
            f"Rooms without matching hotel : "
            f"{orphan_rooms.sum()}"
        )

        # Check for zero/negative room prices, capacities, quantities, non-NPR currencies, and non-nightly rates.
        invalid_price = (
            rooms["price_npr"].isna()
            | (rooms["price_npr"] <= 0)
        )

        print(
            f"Invalid room prices : "
            f"{invalid_price.sum()}"
        )

        invalid_capacity = (
            rooms["capacity"].isna()
            | (rooms["capacity"] <= 0)
        )

        print(
            f"Invalid capacity : "
            f"{invalid_capacity.sum()}"
        )

        invalid_quantity = (
            rooms["quantity"].isna()
            | (rooms["quantity"] < 0)
        )

        print(
            f"Invalid quantity : "
            f"{invalid_quantity.sum()}"
        )

        non_npr = (
            rooms["currency"]
            .fillna("")
            .astype(str)
            .str.upper()
            .ne("NPR")
        )

        print(
            f"Non-NPR currency records : "
            f"{non_npr.sum()}"
        )

        price_period = (
            rooms["price_period"]
            .fillna("")
            .astype(str)
            .str.lower()
        )

        non_nightly = (
            ~price_period.str.contains(
                "night",
                na=False
            )
        )

        print(
            f"Non-nightly price records : "
            f"{non_nightly.sum()}"
        )

        # Count rooms marked sold out or inactive as well as rooms with blank names.
        availability = (
            rooms["availability"]
            .fillna("")
            .astype(str)
            .str.lower()
        )

        inactive = (
            availability
            .isin([
                "inactive",
                "unavailable",
                "sold out",
                "sold_out"
            ])
        )

        print(
            f"Inactive/unavailable rooms : "
            f"{inactive.sum()}"
        )

        missing_room_names = (
            rooms["room_name"]
            .fillna("")
            .astype(str)
            .str.strip()
            .eq("")
        )

        print(
            f"Missing room names : "
            f"{missing_room_names.sum()}"
        )

        # Scan each room row individually and collect any validation issues into a report DataFrame.
        for index, row in rooms.iterrows():

            row_issues = []

            if self.is_missing(row["room_id"]):
                row_issues.append(
                    "missing_room_id"
                )

            if self.is_missing(row["hotel_id"]):
                row_issues.append(
                    "missing_hotel_id"
                )

            if (
                str(row["hotel_id"])
                not in known_hotel_ids
            ):
                row_issues.append(
                    "orphan_room"
                )

            price = row["price_npr"]

            if (
                pd.isna(price)
                or price <= 0
            ):
                row_issues.append(
                    "invalid_price"
                )

            capacity = row["capacity"]

            if (
                pd.isna(capacity)
                or capacity <= 0
            ):
                row_issues.append(
                    "invalid_capacity"
                )

            currency = str(
                row["currency"]
            ).strip().upper()

            if currency != "NPR":
                row_issues.append(
                    "non_npr_currency"
                )

            period = str(
                row["price_period"]
            ).lower()

            if "night" not in period:
                row_issues.append(
                    "non_nightly_price"
                )

            if row_issues:

                issues.append({
                    "hotel_id": row["hotel_id"],
                    "room_id": row["room_id"],
                    "room_name": row["room_name"],
                    "issues": "|".join(row_issues)
                })

        issue_df = pd.DataFrame(issues)

        return rooms, issue_df


    # Parses stringified list columns (amenities and nearby_places) into clean Python lists for both DataFrames.
    def normalize_list_columns(
        self,
        hotels,
        rooms
    ):

        for column in [
            "amenities",
            "nearby_places"
        ]:

            if column in hotels.columns:

                hotels[column] = hotels[
                    column
                ].apply(
                    self.parse_list
                )

        if "amenities" in rooms.columns:

            rooms["amenities"] = rooms[
                "amenities"
            ].apply(
                self.parse_list
            )

        return hotels, rooms


    # Converts scraped_at timestamp strings to pandas datetime objects and prints counts of any unparseable dates.
    def validate_dates(
        self,
        hotels,
        rooms
    ):

        print("\n[DATES] VALIDATION")

        hotels["scraped_at"] = pd.to_datetime(
            hotels["scraped_at"],
            errors="coerce"
        )

        rooms["scraped_at"] = pd.to_datetime(
            rooms["scraped_at"],
            errors="coerce"
        )

        invalid_hotel_dates = (
            hotels["scraped_at"].isna().sum()
        )

        invalid_room_dates = (
            rooms["scraped_at"].isna().sum()
        )

        print(
            f"Invalid hotel scraped_at : "
            f"{invalid_hotel_dates}"
        )

        print(
            f"Invalid room scraped_at : "
            f"{invalid_room_dates}"
        )

        return hotels, rooms


    # Writes validated hotel/room DataFrames and their corresponding validation issue CSVs to the validated folder.
    def save_results(
        self,
        hotels,
        rooms,
        hotel_issues,
        room_issues
    ):

        # Build output file paths inside data/accommodation/validated.
        hotels_output = os.path.join(
            self.output_dir,
            "hotels_validated.csv"
        )

        rooms_output = os.path.join(
            self.output_dir,
            "hotel_rooms_validated.csv"
        )

        hotel_issues_output = os.path.join(
            self.output_dir,
            "hotel_validation_issues.csv"
        )

        room_issues_output = os.path.join(
            self.output_dir,
            "room_validation_issues.csv"
        )

        # Export all four CSV files without row indices and print their saved locations.
        hotels.to_csv(
            hotels_output,
            index=False
        )

        rooms.to_csv(
            rooms_output,
            index=False
        )

        hotel_issues.to_csv(
            hotel_issues_output,
            index=False
        )

        room_issues.to_csv(
            room_issues_output,
            index=False
        )

        print("\nOUTPUT FILES")
        print(
            f"Hotels  : {hotels_output}"
        )
        print(
            f"Rooms   : {rooms_output}"
        )
        print(
            f"Hotel issues : {hotel_issues_output}"
        )
        print(
            f"Room issues  : {room_issues_output}"
        )


    # Executes the complete accommodation validation pipeline from loading CSVs through saving validated outputs.
    def run(self):

        # Load raw hotel and room CSV datasets and verify required schema columns.
        hotels, rooms = self.load_data()

        self.validate_columns(
            hotels,
            self.REQUIRED_HOTEL_COLUMNS,
            "HOTELS"
        )

        self.validate_columns(
            rooms,
            self.REQUIRED_ROOM_COLUMNS,
            "ROOMS"
        )

        # Validate hotel records, room records, amenity lists, and scrape timestamps.
        hotels, hotel_issues = (
            self.validate_hotels(hotels)
        )

        rooms, room_issues = (
            self.validate_rooms(
                rooms,
                hotels
            )
        )

        hotels, rooms = (
            self.normalize_list_columns(
                hotels,
                rooms
            )
        )

        hotels, rooms = (
            self.validate_dates(
                hotels,
                rooms
            )
        )

        # Save validated datasets and print final issue counts.
        self.save_results(
            hotels,
            rooms,
            hotel_issues,
            room_issues
        )

        print("\n" + "=" * 70)
        print("ACCOMMODATION VALIDATION COMPLETE")
        print("=" * 70)

        print(
            f"\nHotel issues found : "
            f"{len(hotel_issues)}"
        )

        print(
            f"Room issues found  : "
            f"{len(room_issues)}"
        )


# Run the accommodation validator when this file is executed directly from the command line.
if __name__ == "__main__":

    validator = AccommodationDataValidator()

    validator.run()
