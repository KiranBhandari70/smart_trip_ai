import os
import sys
import ast
import re
import numpy as np
import pandas as pd

from sklearn.preprocessing import StandardScaler, MultiLabelBinarizer
from sklearn.neighbors import NearestNeighbors


# ============================================================
# PATH SETUP
# ============================================================

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
AI_AGENT_DIR = os.path.abspath(
    os.path.join(CURRENT_DIR, "..", "..")
)

if AI_AGENT_DIR not in sys.path:
    sys.path.insert(0, AI_AGENT_DIR)


# ============================================================
# DATA PATHS
# ============================================================

DATA_DIR = os.path.join(
    AI_AGENT_DIR,
    "data",
    "accommodation",
    "validated"
)

HOTELS_FILE = os.path.join(
    DATA_DIR,
    "hotels_validated.csv"
)

ROOMS_FILE = os.path.join(
    DATA_DIR,
    "hotel_rooms_validated.csv"
)


# ============================================================
# HELPERS
# ============================================================

def normalize_text(value):
    if pd.isna(value):
        return ""

    value = str(value).strip().lower()

    value = re.sub(r"[^a-z0-9\s\-]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value


def parse_list(value):
    """
    Converts scraped list fields such as:

        "['Free WiFi', 'Parking']"

    into:

        ['free wifi', 'parking']
    """

    if pd.isna(value):
        return []

    if isinstance(value, list):
        return [
            normalize_text(x)
            for x in value
            if str(x).strip()
        ]

    value = str(value).strip()

    if not value:
        return []

    try:
        parsed = ast.literal_eval(value)

        if isinstance(parsed, list):
            return [
                normalize_text(x)
                for x in parsed
                if str(x).strip()
            ]

    except (ValueError, SyntaxError):
        pass

    # Fallback for comma-separated scraped data
    parts = re.split(r",|\|", value)

    return [
        normalize_text(x)
        for x in parts
        if x.strip()
    ]


def haversine_distance_km(
    lat1,
    lon1,
    lat2,
    lon2
):
    """
    Haversine distance between two geographic coordinates.
    """

    if any(
        pd.isna(x)
        for x in [lat1, lon1, lat2, lon2]
    ):
        return np.nan

    radius = 6371.0

    lat1 = np.radians(float(lat1))
    lat2 = np.radians(float(lat2))

    delta_lat = np.radians(
        float(lat2) - float(lat1)
    )

    delta_lon = np.radians(
        float(lon2) - float(lon1)
    )

    a = (
        np.sin(delta_lat / 2) ** 2
        +
        np.cos(lat1)
        * np.cos(lat2)
        * np.sin(delta_lon / 2) ** 2
    )

    c = 2 * np.arcsin(
        np.sqrt(a)
    )

    return float(radius * c)


# ============================================================
# ACCOMMODATION KNN
# ============================================================

class AccommodationKNN:

    def __init__(
        self,
        hotels_file=HOTELS_FILE,
        rooms_file=ROOMS_FILE
    ):

        self.hotels_file = hotels_file
        self.rooms_file = rooms_file

        self.hotels = pd.read_csv(
            self.hotels_file
        )

        self.rooms = pd.read_csv(
            self.rooms_file
        )

        self._prepare_data()

        self.feature_columns = []

        self.feature_matrix = (
            self._build_features()
        )

        self.scaler = StandardScaler()

        self.scaled_features = (
            self.scaler.fit_transform(
                self.feature_matrix
            )
        )

        self.knn = NearestNeighbors(
            metric="cosine",
            algorithm="brute",
            n_neighbors=min(
                50,
                len(self.hotels)
            )
        )

        self.knn.fit(
            self.scaled_features
        )

    # ========================================================
    # DATA PREPARATION
    # ========================================================

    def _prepare_data(self):

        self.hotels.columns = [
            str(c).strip().lower()
            for c in self.hotels.columns
        ]

        self.rooms.columns = [
            str(c).strip().lower()
            for c in self.rooms.columns
        ]

        # ----------------------------------------------------
        # Normalize hotel IDs
        # ----------------------------------------------------

        self.hotels["hotel_id"] = (
            self.hotels["hotel_id"]
            .astype(str)
            .str.strip()
        )

        self.rooms["hotel_id"] = (
            self.rooms["hotel_id"]
            .astype(str)
            .str.strip()
        )

        # ----------------------------------------------------
        # Numeric fields
        # ----------------------------------------------------

        numeric_hotel_columns = [
            "latitude",
            "longitude",
            "star_rating",
            "review_rating",
            "review_count"
        ]

        for column in numeric_hotel_columns:

            if column in self.hotels.columns:

                self.hotels[column] = pd.to_numeric(
                    self.hotels[column],
                    errors="coerce"
                )

        self.rooms["price_npr"] = pd.to_numeric(
            self.rooms["price_npr"],
            errors="coerce"
        )

        self.rooms["capacity"] = pd.to_numeric(
            self.rooms["capacity"],
            errors="coerce"
        )

        self.rooms["quantity"] = pd.to_numeric(
            self.rooms["quantity"],
            errors="coerce"
        )

        # ----------------------------------------------------
        # Normalize categorical fields
        # ----------------------------------------------------

        for column in [
            "city",
            "country",
            "hotel_name",
            "address",
            "description"
        ]:

            if column in self.hotels.columns:

                self.hotels[column] = (
                    self.hotels[column]
                    .fillna("")
                    .astype(str)
                )

        for column in [
            "room_name",
            "bed_type",
            "view"
        ]:

            if column in self.rooms.columns:

                self.rooms[column] = (
                    self.rooms[column]
                    .fillna("")
                    .astype(str)
                )

        # ----------------------------------------------------
        # Availability
        # ----------------------------------------------------

        self.rooms["availability"] = (
            self.rooms["availability"]
            .fillna("")
            .astype(str)
            .str.lower()
            .str.strip()
        )

        # ----------------------------------------------------
        # Price validity
        #
        # 0 is NOT treated as a free room.
        # It means that a usable price was not supplied.
        # ----------------------------------------------------

        self.rooms["price_valid"] = (
            (self.rooms["price_npr"] > 0)
            &
            self.rooms["price_npr"].notna()
        )

        self.rooms["available"] = (
            self.rooms["availability"]
            == "active"
        )

        # ----------------------------------------------------
        # Valid room records
        # ----------------------------------------------------

        self.valid_rooms = self.rooms[
            self.rooms["price_valid"]
            &
            self.rooms["available"]
            &
            (self.rooms["capacity"] > 0)
        ].copy()

        # ----------------------------------------------------
        # Normalize currencies
        # ----------------------------------------------------

        self.rooms["currency"] = (
            self.rooms["currency"]
            .fillna("NPR")
            .astype(str)
            .str.upper()
            .str.strip()
        )

        self.rooms["currency"] = (
            self.rooms["currency"]
            .replace({
                "RS": "NPR"
            })
        )

        # ----------------------------------------------------
        # Merge room-level information to hotels
        # ----------------------------------------------------

        self.hotel_room_summary = (
            self.valid_rooms
            .groupby("hotel_id")
            .agg(
                min_price_npr=(
                    "price_npr",
                    "min"
                ),
                median_price_npr=(
                    "price_npr",
                    "median"
                ),
                max_price_npr=(
                    "price_npr",
                    "max"
                ),
                room_count=(
                    "room_id",
                    "count"
                ),
                max_capacity=(
                    "capacity",
                    "max"
                )
            )
            .reset_index()
        )

        self.hotels = self.hotels.merge(
            self.hotel_room_summary,
            on="hotel_id",
            how="left"
        )

        self.hotels[
            [
                "min_price_npr",
                "median_price_npr",
                "max_price_npr",
                "room_count",
                "max_capacity"
            ]
        ] = self.hotels[
            [
                "min_price_npr",
                "median_price_npr",
                "max_price_npr",
                "room_count",
                "max_capacity"
            ]
        ].fillna(0)

    # ========================================================
    # FEATURE ENGINEERING
    # ========================================================

    def _build_features(self):

        features = pd.DataFrame(
            index=self.hotels.index
        )

        # ----------------------------------------------------
        # Geographic features
        # ----------------------------------------------------

        features["latitude"] = (
            self.hotels["latitude"]
            .fillna(
                self.hotels["latitude"].median()
            )
        )

        features["longitude"] = (
            self.hotels["longitude"]
            .fillna(
                self.hotels["longitude"].median()
            )
        )

        # ----------------------------------------------------
        # Star rating
        #
        # Missing values use dataset median rather than 0.
        # ----------------------------------------------------

        features["star_rating"] = (
            self.hotels["star_rating"]
            .fillna(
                self.hotels["star_rating"].median()
            )
        )

        # ----------------------------------------------------
        # Review rating
        # ----------------------------------------------------

        features["review_rating"] = (
            self.hotels["review_rating"]
            .fillna(
                self.hotels["review_rating"].median()
            )
        )

        # ----------------------------------------------------
        # Review count
        #
        # Log transformation prevents large counts from
        # dominating the feature space.
        # ----------------------------------------------------

        features["review_count"] = np.log1p(
            self.hotels["review_count"]
            .fillna(0)
        )

        # ----------------------------------------------------
        # Actual room-price statistics
        # ----------------------------------------------------

        features["min_price_npr"] = (
            self.hotels["min_price_npr"]
        )

        features["median_price_npr"] = (
            self.hotels["median_price_npr"]
        )

        features["max_capacity"] = (
            self.hotels["max_capacity"]
        )

        # ----------------------------------------------------
        # City
        # ----------------------------------------------------

        city_values = (
            self.hotels["city"]
            .fillna("")
            .map(normalize_text)
        )

        city_dummies = pd.get_dummies(
            city_values,
            prefix="city"
        )

        features = pd.concat(
            [
                features,
                city_dummies
            ],
            axis=1
        )

        # ----------------------------------------------------
        # Amenities
        # ----------------------------------------------------

        amenities = self.hotels[
            "amenities"
        ].apply(parse_list)

        mlb = MultiLabelBinarizer()

        if len(amenities) > 0:

            amenity_matrix = mlb.fit_transform(
                amenities
            )

            amenity_df = pd.DataFrame(
                amenity_matrix,
                columns=[
                    f"amenity_{x}"
                    for x in mlb.classes_
                ],
                index=self.hotels.index
            )

            features = pd.concat(
                [
                    features,
                    amenity_df
                ],
                axis=1
            )

        self.feature_columns = list(
            features.columns
        )

        return features.astype(float)

    # ========================================================
    # DESTINATION MATCH
    # ========================================================

    def _destination_match(
        self,
        hotel,
        destination
    ):

        if not destination:
            return 0.0

        requested = normalize_text(
            destination
        )

        city = normalize_text(
            hotel.get("city", "")
        )

        address = normalize_text(
            hotel.get("address", "")
        )

        name = normalize_text(
            hotel.get("hotel_name", "")
        )

        if requested == city:
            return 1.0

        if requested in city:
            return 0.95

        if requested in address:
            return 0.90

        if requested in name:
            return 0.85

        return 0.0

    # ========================================================
    # PRICE MATCH
    # ========================================================

    def _price_match(
        self,
        hotel,
        max_price_npr
    ):

        actual_price = float(
            hotel.get(
                "min_price_npr",
                0
            )
        )

        if actual_price <= 0:
            return 0.0

        if max_price_npr is None:
            return 1.0

        max_price_npr = float(
            max_price_npr
        )

        if max_price_npr <= 0:
            return 1.0

        if actual_price <= max_price_npr:
            return 1.0

        # Gradual penalty rather than arbitrary rejection.
        ratio = (
            max_price_npr
            / actual_price
        )

        return float(
            max(
                0.0,
                min(1.0, ratio)
            )
        )

    # ========================================================
    # CAPACITY MATCH
    # ========================================================

    def _capacity_match(
        self,
        hotel,
        required_capacity
    ):

        if not required_capacity:
            return 1.0

        max_capacity = float(
            hotel.get(
                "max_capacity",
                0
            )
        )

        if max_capacity <= 0:
            return 0.0

        required_capacity = float(
            required_capacity
        )

        if max_capacity >= required_capacity:
            return 1.0

        return max_capacity / required_capacity

    # ========================================================
    # LOCATION MATCH
    # ========================================================

    def _location_score(
        self,
        hotel,
        latitude,
        longitude,
        max_distance_km=50
    ):

        if (
            latitude is None
            or longitude is None
        ):
            return 0.5, np.nan

        distance = haversine_distance_km(
            latitude,
            longitude,
            hotel.get("latitude"),
            hotel.get("longitude")
        )

        if pd.isna(distance):
            return 0.0, np.nan

        if distance > max_distance_km:
            return 0.0, distance

        score = max(
            0.0,
            1.0 - (
                distance
                / max_distance_km
            )
        )

        return float(score), distance

    # ========================================================
    # KNN RECOMMENDATION
    # ========================================================

    def recommend(
        self,
        destination=None,
        latitude=None,
        longitude=None,
        travelers=1,
        max_price_npr=None,
        required_capacity=None,
        top_k=10,
        max_distance_km=50
    ):

        if required_capacity is None:
            required_capacity = travelers

        # ----------------------------------------------------
        # Query vector
        # ----------------------------------------------------

        query = self.feature_matrix.median(
            axis=0
        ).to_frame().T

        # ----------------------------------------------------
        # Find nearest hotels
        # ----------------------------------------------------

        candidate_count = min(
            max(top_k * 5, 50),
            len(self.hotels)
        )

        distances, indices = (
            self.knn.kneighbors(
                self.scaler.transform(query),
                n_neighbors=candidate_count
            )
        )

        results = []

        # ----------------------------------------------------
        # Score candidates
        # ----------------------------------------------------

        for knn_distance, index in zip(
            distances[0],
            indices[0]
        ):

            hotel = self.hotels.iloc[
                index
            ]

            destination_score = (
                self._destination_match(
                    hotel,
                    destination
                )
            )

            location_score, distance_km = (
                self._location_score(
                    hotel,
                    latitude,
                    longitude,
                    max_distance_km
                )
            )

            capacity_score = (
                self._capacity_match(
                    hotel,
                    required_capacity
                )
            )

            price_score = (
                self._price_match(
                    hotel,
                    max_price_npr
                )
            )

            # Cosine distance → similarity
            knn_similarity = (
                1.0 - float(knn_distance)
            )

            # ------------------------------------------------
            # Weighted accommodation score
            # ------------------------------------------------

            final_score = (
                0.30 * destination_score
                +
                0.25 * location_score
                +
                0.15 * capacity_score
                +
                0.15 * price_score
                +
                0.15 * max(
                    0.0,
                    knn_similarity
                )
            )

            # ------------------------------------------------
            # Skip hotels with no usable rooms
            # ------------------------------------------------

            if (
                hotel["min_price_npr"] <= 0
                or hotel["room_count"] <= 0
            ):
                continue

            results.append(
                {
                    "hotel_id":
                        hotel["hotel_id"],

                    "hotel_name":
                        hotel["hotel_name"],

                    "city":
                        hotel["city"],

                    "address":
                        hotel["address"],

                    "star_rating":
                        hotel["star_rating"],

                    "review_rating":
                        hotel["review_rating"],

                    "review_count":
                        hotel["review_count"],

                    "latitude":
                        hotel["latitude"],

                    "longitude":
                        hotel["longitude"],

                    "min_price_npr":
                        hotel["min_price_npr"],

                    "median_price_npr":
                        hotel["median_price_npr"],

                    "max_price_npr":
                        hotel["max_price_npr"],

                    "room_count":
                        hotel["room_count"],

                    "max_capacity":
                        hotel["max_capacity"],

                    "distance_km":
                        distance_km,

                    "knn_similarity":
                        knn_similarity,

                    "destination_score":
                        destination_score,

                    "location_score":
                        location_score,

                    "capacity_score":
                        capacity_score,

                    "price_score":
                        price_score,

                    "final_score":
                        final_score
                }
            )

        if not results:
            return []

        results = sorted(
            results,
            key=lambda x: (
                x["final_score"],
                x["destination_score"],
                x["location_score"],
                x["price_score"]
            ),
            reverse=True
        )

        return results[:top_k]


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    print(
        "\n"
        "============================================\n"
        "SMARTTRIP ACCOMMODATION KNN\n"
        "============================================"
    )

    model = AccommodationKNN()

    print(
        f"\nHotels loaded : "
        f"{len(model.hotels)}"
    )

    print(
        f"Valid rooms  : "
        f"{len(model.valid_rooms)}"
    )

    results = model.recommend(
        destination="Kathmandu",
        latitude=27.7172,
        longitude=85.3240,
        travelers=2,
        max_price_npr=6000,
        top_k=10,
        max_distance_km=30
    )

    print(
        "\nTOP ACCOMMODATIONS\n"
    )

    for i, item in enumerate(
        results,
        start=1
    ):

        print(
            f"{i}. "
            f"{item['hotel_name']}"
        )

        print(
            f"   City: "
            f"{item['city']}"
        )

        print(
            f"   Stars: "
            f"{item['star_rating']}"
        )

        print(
            f"   Review: "
            f"{item['review_rating']}"
        )

        print(
            f"   Distance: "
            f"{item['distance_km']:.2f} km"
            if not pd.isna(
                item["distance_km"]
            )
            else
            "   Distance: unavailable"
        )

        print(
            f"   Price from: "
            f"NPR {item['min_price_npr']:,.0f}"
        )

        print(
            f"   Capacity: "
            f"{item['max_capacity']:.0f}"
        )

        print(
            f"   Destination Score: "
            f"{item['destination_score']:.4f}"
        )

        print(
            f"   Location Score: "
            f"{item['location_score']:.4f}"
        )

        print(
            f"   Capacity Score: "
            f"{item['capacity_score']:.4f}"
        )

        print(
            f"   Price Score: "
            f"{item['price_score']:.4f}"
        )

        print(
            f"   KNN Similarity: "
            f"{item['knn_similarity']:.4f}"
        )

        print(
            f"   FINAL SCORE: "
            f"{item['final_score']:.4f}"
        )

        print()