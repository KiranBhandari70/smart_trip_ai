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

    parts = re.split(r",|\|", value)

    return [
        normalize_text(x)
        for x in parts
        if x.strip()
    ]


def parse_urls(value):
    if isinstance(value, list):
        values = value
    elif pd.isna(value) or not str(value).strip():
        return []
    else:
        try:
            values = ast.literal_eval(str(value))
        except (ValueError, SyntaxError):
            values = [str(value)]
    if not isinstance(values, (list, tuple)):
        return []
    return list(dict.fromkeys(
        str(item).strip() for item in values
        if isinstance(item, str) and str(item).strip().startswith(("https://", "http://"))
    ))


def haversine_distance_km(
    lat1,
    lon1,
    lat2,
    lon2
):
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
                100,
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
        if "hotel_url" not in self.hotels.columns:
            self.hotels["hotel_url"] = ""
        if "image_urls" not in self.hotels.columns:
            self.hotels["image_urls"] = "[]"
        self.hotels["image_urls"] = self.hotels["image_urls"].apply(parse_urls)

        self.rooms.columns = [
            str(c).strip().lower()
            for c in self.rooms.columns
        ]

        # ----------------------------------------------------
        # IDs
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

        self.rooms["room_id"] = (
            self.rooms["room_id"]
            .astype(str)
            .str.strip()
        )

        # ----------------------------------------------------
        # Numeric hotel fields
        # ----------------------------------------------------

        for column in [
            "latitude",
            "longitude",
            "star_rating",
            "review_rating",
            "review_count"
        ]:

            self.hotels[column] = pd.to_numeric(
                self.hotels[column],
                errors="coerce"
            )

        # ----------------------------------------------------
        # Numeric room fields
        # ----------------------------------------------------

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
        # Text
        # ----------------------------------------------------

        for column in [
            "city",
            "country",
            "hotel_name",
            "address",
            "description"
        ]:

            self.hotels[column] = (
                self.hotels[column]
                .fillna("")
                .astype(str)
            )

        # Exclude non-accommodation vehicle/car-rental listings scraped into the hotel directory.
        non_hotel_mask = self.hotels["hotel_name"].str.lower().str.contains(
            r"\b(?:micro\s*van|car\s*rental|sedan\s*cab|four\s*wheel\s*jeep|seater\s*(?:van|bus|jeep|coaster|hiace)|vehicle\s*rental)\b",
            regex=True,
            na=False,
        )
        if non_hotel_mask.any():
            self.hotels = self.hotels.loc[~non_hotel_mask].reset_index(drop=True)

        for column in [
            "room_name",
            "bed_type",
            "view"
        ]:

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
        # Currency normalization
        # ----------------------------------------------------

        self.rooms["currency"] = (
            self.rooms["currency"]
            .fillna("")
            .astype(str)
            .str.upper()
            .str.strip()
            .replace({
                "RS": "NPR"
            })
        )

        # ----------------------------------------------------
        # Valid room
        #
        # Price 0 is NOT considered free.
        # ----------------------------------------------------

        self.rooms["price_valid"] = (
            (self.rooms["price_npr"] >= 300)
            &
            (self.rooms["price_npr"] <= 100000)
            &
            self.rooms["price_npr"].notna()
            &
            self.rooms["currency"].eq("NPR")
        )

        self.rooms["available"] = (
            self.rooms["availability"] == "active"
        )

        self.rooms["capacity_valid"] = (
            self.rooms["capacity"] > 0
        )

        self.valid_rooms = self.rooms[
            self.rooms["price_valid"]
            &
            self.rooms["available"]
            &
            self.rooms["capacity_valid"]
        ].copy()

        # ----------------------------------------------------
        # Room statistics per hotel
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

        for column in [
            "min_price_npr",
            "median_price_npr",
            "max_price_npr",
            "room_count",
            "max_capacity"
        ]:

            self.hotels[column] = (
                self.hotels[column]
                .fillna(0)
            )

        # ----------------------------------------------------
        # Dataset price statistics
        #
        # Used only for normalization.
        # Original room prices are never modified.
        # ----------------------------------------------------

        valid_prices = (
            self.valid_rooms["price_npr"]
            .dropna()
        )

        self.price_median = float(
            valid_prices.median()
        )

        self.price_q25 = float(
            valid_prices.quantile(0.25)
        )

        self.price_q75 = float(
            valid_prices.quantile(0.75)
        )

        self.price_max = float(
            valid_prices.max()
        )

    # ========================================================
    # FEATURE ENGINEERING
    # ========================================================

    def _build_features(self):

        features = pd.DataFrame(
            index=self.hotels.index
        )

        # ----------------------------------------------------
        # Geographic coordinates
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
        # ----------------------------------------------------

        features["review_count"] = np.log1p(
            self.hotels["review_count"]
            .fillna(0)
        )

        # ----------------------------------------------------
        # Real room-price features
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
    # QUERY VECTOR
    # ========================================================

    def _build_query_vector(
        self,
        destination=None,
        latitude=None,
        longitude=None,
        travelers=1,
        max_price_npr=None,
        preferred_star_rating=None
    ):
        """
        Build a personalized query vector.

        The query is constructed using the user's actual
        accommodation requirements rather than the median hotel.
        """

        query = pd.Series(
            0.0,
            index=self.feature_matrix.columns
        )

        # ----------------------------------------------------
        # Location
        # ----------------------------------------------------

        if latitude is None:
            latitude = float(
                self.hotels["latitude"].median()
            )

        if longitude is None:
            longitude = float(
                self.hotels["longitude"].median()
            )

        query["latitude"] = float(
            latitude
        )

        query["longitude"] = float(
            longitude
        )

        # ----------------------------------------------------
        # Capacity
        # ----------------------------------------------------

        query["max_capacity"] = float(
            travelers
        )

        # ----------------------------------------------------
        # Price preference
        #
        # Actual price remains untouched.
        # This value only represents the user's desired
        # maximum nightly price in the ML query.
        # ----------------------------------------------------

        if max_price_npr is not None:

            query["min_price_npr"] = float(
                max_price_npr
            )

            query["median_price_npr"] = float(
                max_price_npr
            )

        else:

            query["min_price_npr"] = (
                self.price_median
            )

            query["median_price_npr"] = (
                self.price_median
            )

        # ----------------------------------------------------
        # Star preference
        # ----------------------------------------------------

        if preferred_star_rating is not None:

            query["star_rating"] = float(
                preferred_star_rating
            )

        else:

            query["star_rating"] = float(
                self.hotels["star_rating"].median()
            )

        # ----------------------------------------------------
        # Review rating
        #
        # No user preference supplied, so use dataset median.
        # ----------------------------------------------------

        query["review_rating"] = float(
            self.hotels["review_rating"].median()
        )

        query["review_count"] = 0.0

        # ----------------------------------------------------
        # Destination/city
        # ----------------------------------------------------

        if destination:

            destination_normalized = (
                normalize_text(destination)
            )

            city_column = (
                f"city_{destination_normalized}"
            )

            matched_city_col = False
            if city_column in query.index:
                query[city_column] = 1.0
                matched_city_col = True

            else:
                # Partial city matching
                for column in query.index:

                    if not column.startswith(
                        "city_"
                    ):
                        continue

                    city_name = (
                        column[5:]
                    )

                    if (
                        destination_normalized
                        in city_name
                        or
                        city_name
                        in destination_normalized
                    ):
                        query[column] = 1.0
                        matched_city_col = True

            if not matched_city_col:
                try:
                    from services.district_boundaries import (
                        TRAINED_DISTRICT_META,
                        district_id_for_destination_or_coords,
                    )
                    d_id = district_id_for_destination_or_coords(
                        destination,
                        latitude,
                        longitude,
                    )
                    if d_id and d_id in TRAINED_DISTRICT_META:
                        for h_city in TRAINED_DISTRICT_META[d_id]["hotel_cities"]:
                            col = f"city_{normalize_text(h_city)}"
                            if col in query.index:
                                query[col] = 1.0
                except Exception:
                    pass

        return query

    # ========================================================
    # DESTINATION SCORE
    # ========================================================

    def _destination_match(
        self,
        hotel,
        destination,
        target_district_id=None,
    ):

        if not destination:
            return 0.5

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

        if target_district_id:
            try:
                from services.district_boundaries import TRAINED_DISTRICT_META
                meta = TRAINED_DISTRICT_META.get(target_district_id)
                if meta and city in [normalize_text(c) for c in meta.get("hotel_cities", [])]:
                    return 0.80
            except Exception:
                pass

        return 0.0

    # ========================================================
    # LOCATION SCORE
    # ========================================================

    def _location_score(
        self,
        hotel,
        latitude,
        longitude,
        max_distance_km,
        same_district=False,
    ):

        if (
            latitude is None
            or longitude is None
        ):
            return 0.5, np.nan

        distance = haversine_distance_km(
            latitude,
            longitude,
            hotel["latitude"],
            hotel["longitude"]
        )

        if pd.isna(distance):
            return 0.0, np.nan

        effective_max = (
            max(float(max_distance_km), 90.0)
            if same_district and distance > max_distance_km
            else max_distance_km
        )

        if distance > effective_max:
            return 0.0, distance

        score = max(
            0.0,
            1.0 - (
                distance
                / effective_max
            )
        )

        return float(score), float(
            distance
        )

    # ========================================================
    # CAPACITY SCORE
    # ========================================================

    def _capacity_score(
        self,
        capacity,
        travelers
    ):

        if travelers <= 0:
            return 0.0

        if capacity >= travelers:
            return 1.0

        if capacity <= 0:
            return 0.0

        return float(
            capacity / travelers
        )

    # ========================================================
    # PRICE SCORE
    # ========================================================

    def _price_score(
        self,
        price,
        max_price_npr
    ):

        if (
            price is None
            or pd.isna(price)
            or price <= 0
        ):
            return 0.0

        if (
            max_price_npr is None
            or max_price_npr <= 0
        ):
            return 1.0

        # Within requested budget.
        if price <= max_price_npr:
            return 1.0

        # Over budget:
        # progressively reduce score.
        ratio = (
            max_price_npr
            / price
        )

        return float(
            max(
                0.0,
                min(1.0, ratio)
            )
        )

    # ========================================================
    # SELECT ACTUAL ROOM
    # ========================================================

    def _select_room(
        self,
        hotel_id,
        travelers,
        max_price_npr=None
    ):

        rooms = self.valid_rooms[
            self.valid_rooms["hotel_id"]
            == str(hotel_id)
        ].copy()

        if rooms.empty:
            return None

        # ----------------------------------------------------
        # Capacity filter
        # ----------------------------------------------------

        suitable = rooms[
            rooms["capacity"] >= travelers
        ].copy()

        if suitable.empty:
            # If no room directly satisfies capacity,
            # retain available rooms and let capacity score
            # penalize them.
            suitable = rooms.copy()

        # ----------------------------------------------------
        # Prefer rooms within the requested budget.
        # ----------------------------------------------------

        if (
            max_price_npr is not None
            and max_price_npr > 0
        ):

            within_budget = suitable[
                suitable["price_npr"]
                <= max_price_npr
            ].copy()

            if not within_budget.empty:
                suitable = within_budget

        # ----------------------------------------------------
        # Select the cheapest suitable actual room.
        # ----------------------------------------------------

        suitable = suitable.sort_values(
            [
                "price_npr",
                "capacity"
            ],
            ascending=[
                True,
                True
            ]
        )

        return suitable.iloc[0].to_dict()

    # ========================================================
    # RECOMMEND
    # ========================================================

    def recommend(
        self,
        destination=None,
        latitude=None,
        longitude=None,
        travelers=1,
        max_price_npr=None,
        preferred_star_rating=None,
        top_k=10,
        max_distance_km=50
    ):

        # ----------------------------------------------------
        # Build personalized query
        # ----------------------------------------------------

        query = self._build_query_vector(
            destination=destination,
            latitude=latitude,
            longitude=longitude,
            travelers=travelers,
            max_price_npr=max_price_npr,
            preferred_star_rating=preferred_star_rating
        )

        # ----------------------------------------------------
        # Align query exactly with training features
        # ----------------------------------------------------

        query = query[
            self.feature_matrix.columns
        ]

        # ----------------------------------------------------
        # Scale query using fitted scaler
        # ----------------------------------------------------

        query_scaled = (
            self.scaler.transform(
                query.to_frame().T
            )
        )

        # ----------------------------------------------------
        # KNN candidate search
        # ----------------------------------------------------

        candidate_count = min(
            max(top_k * 10, 100),
            len(self.hotels)
        )

        distances, indices = (
            self.knn.kneighbors(
                query_scaled,
                n_neighbors=candidate_count
            )
        )

        target_district_id = None
        try:
            from services.district_boundaries import district_id_for_destination_or_coords
            target_district_id = district_id_for_destination_or_coords(
                destination,
                latitude,
                longitude,
            )
        except Exception:
            target_district_id = None

        results = []

        # ----------------------------------------------------
        # Process candidates
        # ----------------------------------------------------

        for knn_distance, index in zip(
            distances[0],
            indices[0]
        ):

            hotel = self.hotels.iloc[
                index
            ]

            # ------------------------------------------------
            # Actual room from Yatra
            # ------------------------------------------------

            room = self._select_room(
                hotel_id=hotel["hotel_id"],
                travelers=travelers,
                max_price_npr=max_price_npr
            )

            if room is None:
                continue

            # ------------------------------------------------
            # Scores
            # ------------------------------------------------

            destination_score = (
                self._destination_match(
                    hotel,
                    destination,
                    target_district_id=target_district_id,
                )
            )

            location_score, distance_km = (
                self._location_score(
                    hotel,
                    latitude,
                    longitude,
                    max_distance_km,
                    same_district=(destination_score >= 0.80),
                )
            )

            capacity_score = (
                self._capacity_score(
                    room["capacity"],
                    travelers
                )
            )

            price_score = (
                self._price_score(
                    room["price_npr"],
                    max_price_npr
                )
            )

            knn_similarity = max(
                0.0,
                1.0 - float(knn_distance)
            )

            # ------------------------------------------------
            # Final ranking
            # ------------------------------------------------
            #
            # KNN = candidate similarity
            # Explicit scores = user constraints
            #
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
                0.15 * knn_similarity
            )

            results.append(
                {
                    "hotel_id":
                        hotel["hotel_id"],

                    "hotel_name":
                        hotel["hotel_name"],

                    "hotel_url":
                        hotel.get("hotel_url", ""),

                    "image_urls":
                        hotel.get("image_urls", []),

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

                    # ------------------------------
                    # Actual selected room
                    # ------------------------------

                    "room_id":
                        room["room_id"],

                    "room_name":
                        room["room_name"],

                    "bed_type":
                        room["bed_type"],

                    "view":
                        room["view"],

                    "capacity":
                        room["capacity"],

                    "actual_price_npr":
                        room["price_npr"],

                    "currency":
                        room["currency"],

                    "price_period":
                        room["price_period"],

                    "availability":
                        room["availability"],

                    "quantity":
                        room["quantity"],

                    "amenities":
                        room["amenities"],

                    "scraped_at":
                        room["scraped_at"],

                    # ------------------------------
                    # Scores
                    # ------------------------------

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
                        final_score,

                    # ------------------------------
                    # Price source
                    # ------------------------------

                    "price_source":
                        "Yatra For Fun"
                }
            )

        if not results:
            return []

        # ----------------------------------------------------
        # Final ranking
        # ----------------------------------------------------

        results = sorted(
            results,
            key=lambda x: (
                x["final_score"],
                x["destination_score"],
                x["price_score"],
                x["capacity_score"],
                -(
                    x["distance_km"]
                    if not pd.isna(
                        x["distance_km"]
                    )
                    else 999999
                )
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

    print(
        f"Price median : "
        f"NPR {model.price_median:,.0f}"
    )

    print(
        f"Price Q25    : "
        f"NPR {model.price_q25:,.0f}"
    )

    print(
        f"Price Q75    : "
        f"NPR {model.price_q75:,.0f}"
    )

    # ========================================================
    # USER ACCOMMODATION REQUEST
    # ========================================================

    destination = "Kathmandu"

    latitude = 27.7172
    longitude = 85.3240

    travelers = 2

    max_price_npr = 6000

    results = model.recommend(
        destination=destination,
        latitude=latitude,
        longitude=longitude,
        travelers=travelers,
        max_price_npr=max_price_npr,
        top_k=10,
        max_distance_km=30
    )

    # ========================================================
    # OUTPUT
    # ========================================================

    print(
        "\n"
        "USER REQUEST"
    )

    print(
        f"Destination : {destination}"
    )

    print(
        f"Travelers   : {travelers}"
    )

    print(
        f"Max budget  : NPR {max_price_npr:,.0f}/night"
    )

    print(
        "\n"
        "TOP ACCOMMODATIONS\n"
    )

    for i, item in enumerate(
        results,
        start=1
    ):

        print(
            f"{i}. {item['hotel_name']}"
        )

        print(
            f"   City: "
            f"{item['city']}"
        )

        print(
            f"   Room: "
            f"{item['room_name']}"
        )

        print(
            f"   Capacity: "
            f"{item['capacity']:.0f}"
        )

        print(
            f"   Actual Price: "
            f"NPR {item['actual_price_npr']:,.0f}"
        )

        print(
            f"   Price Source: "
            f"{item['price_source']}"
        )

        if pd.isna(
            item["distance_km"]
        ):
            print(
                "   Distance: unavailable"
            )
        else:
            print(
                f"   Distance: "
                f"{item['distance_km']:.2f} km"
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
