import os
import ast
import re
import pandas as pd


class AccommodationDataValidator:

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

    def __init__(self, data_dir=None):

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

    # ---------------------------------------------------------
    # Utility
    # ---------------------------------------------------------

    @staticmethod
    def is_missing(value):

        if value is None:
            return True

        if pd.isna(value):
            return True

        if isinstance(value, str):
            return value.strip() == ""

        return False

    @staticmethod
    def parse_list(value):

        if AccommodationDataValidator.is_missing(value):
            return []

        if isinstance(value, list):
            return value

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

    @staticmethod
    def clean_text(value):

        if AccommodationDataValidator.is_missing(value):
            return ""

        value = str(value)

        # Remove HTML
        value = re.sub(
            r"<[^>]+>",
            " ",
            value
        )

        # Decode common escaped HTML
        value = (
            value
            .replace("&amp;", "&")
            .replace("&nbsp;", " ")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
        )

        # Normalize whitespace
        value = re.sub(
            r"\s+",
            " ",
            value
        )

        return value.strip()

    # ---------------------------------------------------------
    # Load
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Column validation
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Hotel validation
    # ---------------------------------------------------------

    def validate_hotels(self, hotels):

        issues = []

        print("\n[HOTELS] VALIDATION")

        # Missing hotel IDs
        missing_ids = hotels["hotel_id"].isna().sum()

        print(
            f"Missing hotel IDs : {missing_ids}"
        )

        # Duplicate IDs
        duplicate_ids = (
            hotels["hotel_id"]
            .duplicated(keep=False)
            .sum()
        )

        print(
            f"Duplicate hotel IDs : {duplicate_ids}"
        )

        # Duplicate URLs
        duplicate_urls = (
            hotels["hotel_url"]
            .duplicated(keep=False)
            .sum()
        )

        print(
            f"Duplicate hotel URLs : {duplicate_urls}"
        )

        # Coordinates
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

        # Star rating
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

        # Reviews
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

        # Suspicious descriptions
        suspicious_description = hotels[
            "description"
        ].fillna("").astype(str).str.strip().str.match(
            r"^\$?\d+(\.\d+)?$"
        )

        print(
            f"Suspicious descriptions : "
            f"{suspicious_description.sum()}"
        )

        # Missing names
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

        # Country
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

        # Total rooms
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

        # Suspicious non-hotel names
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

        # Build issue table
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

    # ---------------------------------------------------------
    # Room validation
    # ---------------------------------------------------------

    def validate_rooms(
        self,
        rooms,
        hotels
    ):

        issues = []

        print("\n[ROOMS] VALIDATION")

        # Numeric fields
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

        # Missing room IDs
        missing_room_ids = (
            rooms["room_id"].isna().sum()
        )

        print(
            f"Missing room IDs : "
            f"{missing_room_ids}"
        )

        # Duplicate room IDs
        duplicate_room_ids = (
            rooms["room_id"]
            .duplicated(keep=False)
            .sum()
        )

        print(
            f"Duplicate room IDs : "
            f"{duplicate_room_ids}"
        )

        # Missing hotel IDs
        missing_hotel_ids = (
            rooms["hotel_id"].isna().sum()
        )

        print(
            f"Missing hotel IDs : "
            f"{missing_hotel_ids}"
        )

        # Room IDs not belonging to hotels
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

        # Prices
        invalid_price = (
            rooms["price_npr"].isna()
            | (rooms["price_npr"] <= 0)
        )

        print(
            f"Invalid room prices : "
            f"{invalid_price.sum()}"
        )

        # Capacity
        invalid_capacity = (
            rooms["capacity"].isna()
            | (rooms["capacity"] <= 0)
        )

        print(
            f"Invalid capacity : "
            f"{invalid_capacity.sum()}"
        )

        # Quantity
        invalid_quantity = (
            rooms["quantity"].isna()
            | (rooms["quantity"] < 0)
        )

        print(
            f"Invalid quantity : "
            f"{invalid_quantity.sum()}"
        )

        # Currency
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

        # Price period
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

        # Availability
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

        # Empty room names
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

        # Row-level issues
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

    # ---------------------------------------------------------
    # Clean list columns
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Date validation
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Save
    # ---------------------------------------------------------

    def save_results(
        self,
        hotels,
        rooms,
        hotel_issues,
        room_issues
    ):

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

    # ---------------------------------------------------------
    # Run
    # ---------------------------------------------------------

    def run(self):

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


if __name__ == "__main__":

    validator = AccommodationDataValidator()

    validator.run()