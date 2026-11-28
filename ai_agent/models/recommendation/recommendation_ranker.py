import os
import sys
import math
import re
import pandas as pd

# ---------------------------------------------------------
# Allow imports when running this file directly
# ---------------------------------------------------------

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

AI_AGENT_DIR = os.path.abspath(
    os.path.join(CURRENT_DIR, "..", "..")
)

if AI_AGENT_DIR not in sys.path:
    sys.path.insert(0, AI_AGENT_DIR)

from models.recommendation.attraction_knn import AttractionKNN
from services.destination_scope import ERROR_MESSAGE, UnsupportedDestinationError


# =========================================================
# CONFIGURATION
# =========================================================

DATA_DIR = os.path.join(
    AI_AGENT_DIR,
    "data",
    "processed",
)

DISTRICTS_FILE = os.path.join(
    DATA_DIR,
    "districts.csv",
)

DESTINATIONS_FILE = os.path.join(
    DATA_DIR,
    "destinations.csv",
)

SEASONALITY_FILE = os.path.join(
    DATA_DIR,
    "seasonality.csv",
)


# =========================================================
# FINAL RANKING WEIGHTS
# =========================================================

WEIGHTS = {
    "interest": 0.40,
    "destination": 0.20,
    "season": 0.15,
    "distance": 0.15,
    "duration": 0.10,
}


# =========================================================
# TEXT NORMALIZATION
# =========================================================

def normalize_text(value):
    """
    Normalize text for reliable matching.

    Examples:

        " Lalitpur "
            -> "lalitpur"

        "AUTUMN"
            -> "autumn"
    """

    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    value = str(value).strip().lower()

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value


# =========================================================
# SEASON NORMALIZATION
# =========================================================

def normalize_season(season):
    """
    Normalize season names.

    Examples:

        Autumn
        Autumn (Sep-Nov)
        Autumn (Oct-Nov)
            -> autumn

        Spring
        Spring (Mar-May)
            -> spring

        Winter
        Winter (Dec-Feb)
            -> winter

        Summer
        Monsoon
        Monsoon/Summer
            -> monsoon
    """

    if season is None:
        return ""

    try:
        if pd.isna(season):
            return ""
    except (TypeError, ValueError):
        pass

    value = normalize_text(season)

    if "autumn" in value:
        return "autumn"

    if "spring" in value:
        return "spring"

    if "winter" in value:
        return "winter"

    if "monsoon" in value or "summer" in value:
        return "monsoon"

    return value


# =========================================================
# SAFE FLOAT
# =========================================================

def safe_float(value):
    """
    Safely convert a value to float.

    Returns:
        float
        None if conversion fails.
    """

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    try:
        return float(value)
    except (
        TypeError,
        ValueError,
    ):
        return None


# =========================================================
# HAVERSINE DISTANCE
# =========================================================

def haversine_distance_km(
    lat1,
    lon1,
    lat2,
    lon2,
):
    """
    Calculate great-circle distance between two coordinates.

    Returns:
        Distance in kilometers.
        None if coordinates are unavailable.
    """

    lat1 = safe_float(lat1)
    lon1 = safe_float(lon1)
    lat2 = safe_float(lat2)
    lon2 = safe_float(lon2)

    if any(
        value is None
        for value in [
            lat1,
            lon1,
            lat2,
            lon2,
        ]
    ):
        return None

    earth_radius_km = 6371.0

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)

    delta_lat = math.radians(
        lat2 - lat1
    )

    delta_lon = math.radians(
        lon2 - lon1
    )

    a = (
        math.sin(delta_lat / 2) ** 2
        +
        math.cos(lat1_rad)
        *
        math.cos(lat2_rad)
        *
        math.sin(delta_lon / 2) ** 2
    )

    # Numerical safety.
    a = max(
        0.0,
        min(1.0, a),
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )

    return earth_radius_km * c


# =========================================================
# RECOMMENDATION RANKER
# =========================================================

class RecommendationRanker:

    def __init__(self):

        # =================================================
        # LOAD DATA
        # =================================================

        self.districts = pd.read_csv(
            DISTRICTS_FILE
        )

        self.destinations = pd.read_csv(
            DESTINATIONS_FILE
        )

        self.seasonality = pd.read_csv(
            SEASONALITY_FILE
        )

        # =================================================
        # NORMALIZE DISTRICT DATA
        # =================================================

        self.districts.columns = [
            normalize_text(column)
            for column in self.districts.columns
        ]

        if "district_id" not in self.districts.columns:
            raise ValueError(
                "districts.csv must contain "
                "'district_id'."
            )

        if "district_name" not in self.districts.columns:
            raise ValueError(
                "districts.csv must contain "
                "'district_name'."
            )

        self.districts["district_id"] = (
            self.districts["district_id"]
            .astype(str)
            .apply(normalize_text)
        )

        self.districts["district_name_normalized"] = (
            self.districts["district_name"]
            .astype(str)
            .apply(normalize_text)
        )

        # =================================================
        # NORMALIZE DESTINATION DATA
        # =================================================

        self.destinations.columns = [
            normalize_text(column)
            for column in self.destinations.columns
        ]

        # Dataset originally contains "lomgitude".
        if "lomgitude" in self.destinations.columns:

            self.destinations.rename(
                columns={
                    "lomgitude": "longitude"
                },
                inplace=True,
            )

        required_destination_columns = [
            "destination_id",
            "destination_name",
            "district_id",
        ]

        for column in required_destination_columns:

            if column not in self.destinations.columns:

                raise ValueError(
                    "destinations.csv must contain "
                    f"'{column}'."
                )

        self.destinations["destination_id"] = (
            self.destinations["destination_id"]
            .astype(str)
            .apply(normalize_text)
        )

        self.destinations["destination_name_normalized"] = (
            self.destinations["destination_name"]
            .astype(str)
            .apply(normalize_text)
        )

        self.destinations["district_id"] = (
            self.destinations["district_id"]
            .astype(str)
            .apply(normalize_text)
        )

        # =================================================
        # NORMALIZE SEASONALITY DATA
        # =================================================

        self.seasonality.columns = [
            normalize_text(column)
            for column in self.seasonality.columns
        ]

        if "destination_id" not in self.seasonality.columns:
            raise ValueError(
                "seasonality.csv must contain "
                "'destination_id'."
            )

        if "season" not in self.seasonality.columns:
            raise ValueError(
                "seasonality.csv must contain "
                "'season'."
            )

        self.seasonality["destination_id"] = (
            self.seasonality["destination_id"]
            .astype(str)
            .apply(normalize_text)
        )

        self.seasonality["season_normalized"] = (
            self.seasonality["season"]
            .astype(str)
            .apply(normalize_season)
        )

        # =================================================
        # KNN MODEL
        # =================================================

        self.knn = AttractionKNN()

    # =====================================================
    # DESTINATION MATCHING
    # =====================================================

    def get_requested_destination(
        self,
        destination_name,
        latitude=None,
        longitude=None,
    ):
        """
        Resolve a user destination request.

        Supports:

            Specific destination
                e.g. Pokhara
                e.g. Sarangkot
                e.g. Godawari
                e.g. Annapurna Base Camp

            District
                e.g. Lalitpur
                e.g. Kaski
                e.g. Chitwan

            Any place, trek, village, attraction, or geolocation inside the
            seven trained districts' boundaries.

        Returns:

            {
                "type": "destination" | "district",
                "destination": pandas Series | None,
                "district_id": str | None,
                "name": str
            }

        Returns None if no match exists.
        """

        raw_destination_name = destination_name

        if destination_name is None and (latitude is None or longitude is None):
            return None

        try:
            if destination_name is not None and pd.isna(destination_name):
                destination_name = ""
        except (TypeError, ValueError):
            pass

        destination_name = normalize_text(
            destination_name
        )

        if not destination_name and (latitude is None or longitude is None):
            return None

        def contained_match(frame, name_column, id_column, result_type):
            """Match 'Pokhara, Nepal' to trained name 'Pokhara' (longest first)."""
            best = None
            best_length = 0
            for _, row in frame.iterrows():
                trained_name = normalize_text(row.get(name_column, ""))
                if not trained_name or len(trained_name) < 3:
                    continue
                if trained_name == destination_name or trained_name in destination_name:
                    if len(trained_name) > best_length:
                        best = row
                        best_length = len(trained_name)
            if best is None:
                return None
            return {
                "type": result_type,
                "destination": best if result_type == "destination" else None,
                "district_id": normalize_text(best.get(id_column, "")),
                "name": best.get(
                    "destination_name" if result_type == "destination" else "district_name",
                    destination_name,
                ),
            }

        # =================================================
        # 1. EXACT DESTINATION MATCH
        # =================================================

        exact_destination = self.destinations[
            self.destinations[
                "destination_name_normalized"
            ]
            ==
            destination_name
        ]

        if not exact_destination.empty:

            destination = (
                exact_destination.iloc[0]
            )

            return {
                "type": "destination",

                "destination": destination,

                "district_id": normalize_text(
                    destination.get(
                        "district_id",
                        "",
                    )
                ),

                "name": destination.get(
                    "destination_name",
                    destination_name,
                ),
            }

        # =================================================
        # 2. PARTIAL DESTINATION MATCH
        # =================================================

        partial_destination = self.destinations[
            self.destinations[
                "destination_name_normalized"
            ]
            .str.contains(
                destination_name,
                na=False,
                regex=False,
            )
        ]

        if not partial_destination.empty:

            destination = (
                partial_destination.iloc[0]
            )

            return {
                "type": "destination",

                "destination": destination,

                "district_id": normalize_text(
                    destination.get(
                        "district_id",
                        "",
                    )
                ),

                "name": destination.get(
                    "destination_name",
                    destination_name,
                ),
            }

        # =================================================
        # 3. EXACT DISTRICT MATCH
        # =================================================

        exact_district = self.districts[
            self.districts[
                "district_name_normalized"
            ]
            ==
            destination_name
        ]

        if not exact_district.empty:

            district = (
                exact_district.iloc[0]
            )

            return {
                "type": "district",

                "destination": None,

                "district_id": normalize_text(
                    district.get(
                        "district_id",
                        "",
                    )
                ),

                "name": district.get(
                    "district_name",
                    destination_name,
                ),
            }

        # =================================================
        # 4. PARTIAL DISTRICT MATCH
        # =================================================

        partial_district = self.districts[
            self.districts[
                "district_name_normalized"
            ]
            .str.contains(
                destination_name,
                na=False,
                regex=False,
            )
        ]

        if not partial_district.empty:

            district = (
                partial_district.iloc[0]
            )

            return {
                "type": "district",

                "destination": None,

                "district_id": normalize_text(
                    district.get(
                        "district_id",
                        "",
                    )
                ),

                "name": district.get(
                    "district_name",
                    destination_name,
                ),
            }

        # =================================================
        # 5. CONTAINED TRAINED-NAME MATCH
        # =================================================
        # Geocoders often return "Pokhara, Gandaki Province, Nepal".
        contained_destination = contained_match(
            self.destinations,
            "destination_name_normalized",
            "district_id",
            "destination",
        )
        if contained_destination:
            return contained_destination

        # =================================================
        # 6. GAZETTEER, ATTRACTIONS & DISTRICT BOUNDARY MATCH
        # =================================================
        from services.district_boundaries import resolve_place_in_trained_districts
        boundary_resolved = resolve_place_in_trained_districts(
            raw_destination_name,
            latitude=latitude,
            longitude=longitude,
            destinations_df=self.destinations,
            districts_df=self.districts,
            attractions_df=getattr(self.knn, "attractions", None),
        )
        if boundary_resolved:
            return boundary_resolved

        contained_district = contained_match(
            self.districts,
            "district_name_normalized",
            "district_id",
            "district",
        )
        if contained_district:
            return contained_district

        return None

    # =====================================================
    # DESTINATION SCORE
    # =====================================================

    def calculate_destination_score(
        self,
        row,
        requested_destination,
    ):
        """
        Calculate destination relevance.

        Specific destination:

            Exact destination       -> 1.00
            Same district <= 10 km  -> 0.85
            Same district <= 25 km  -> 0.75
            Same district <= 50 km  -> 0.65
            Same district > 50 km   -> 0.60

            Different district <=10 -> 0.65
            Different district <=25 -> 0.55
            Different district <=50 -> 0.40
            Otherwise               -> 0.00

        District request:

            Same district            -> 1.00
            Different district       -> 0.00
        """

        # =================================================
        # NO DESTINATION PREFERENCE
        # =================================================

        if requested_destination is None:

            return (
                0.50,
                "No destination preference",
            )

        request_type = requested_destination.get(
            "type"
        )

        requested_destination_row = (
            requested_destination.get(
                "destination"
            )
        )

        requested_district_id = normalize_text(
            requested_destination.get(
                "district_id",
                "",
            )
        )

        # =================================================
        # DISTRICT REQUEST
        # =================================================

        if request_type == "district":

            candidate_district_id = normalize_text(
                row.get(
                    "district_id",
                    "",
                )
            )

            if (
                candidate_district_id
                and requested_district_id
                and candidate_district_id
                ==
                requested_district_id
            ):

                return (
                    1.00,
                    "Requested district match: "
                    f"{requested_destination.get('name')}",
                )

            return (
                0.00,
                "Outside requested district: "
                f"{requested_destination.get('name')}",
            )

        # =================================================
        # SPECIFIC DESTINATION REQUEST
        # =================================================

        if request_type == "destination":

            attraction_destination_id = normalize_text(
                row.get(
                    "destination_id",
                    "",
                )
            )

            requested_destination_id = ""

            if requested_destination_row is not None:

                requested_destination_id = (
                    normalize_text(
                        requested_destination_row.get(
                            "destination_id",
                            "",
                        )
                    )
                )

            # -------------------------------------------------
            # Exact destination
            # -------------------------------------------------

            if (
                attraction_destination_id
                and
                requested_destination_id
                and
                attraction_destination_id
                ==
                requested_destination_id
            ):

                return (
                    1.00,
                    "Exact destination match",
                )

            # -------------------------------------------------
            # District comparison
            # -------------------------------------------------

            attraction_district_id = normalize_text(
                row.get(
                    "district_id",
                    "",
                )
            )

            same_district = (
                bool(attraction_district_id)
                and
                bool(requested_district_id)
                and
                attraction_district_id
                ==
                requested_district_id
            )

            # -------------------------------------------------
            # Destination coordinates
            # -------------------------------------------------

            candidate_latitude = row.get(
                "destination_latitude"
            )

            candidate_longitude = row.get(
                "destination_longitude"
            )

            requested_latitude = None
            requested_longitude = None

            if requested_destination_row is not None:

                requested_latitude = (
                    requested_destination_row.get(
                        "latitude"
                    )
                )

                requested_longitude = (
                    requested_destination_row.get(
                        "longitude"
                    )
                )

            distance_km = haversine_distance_km(
                requested_latitude,
                requested_longitude,
                candidate_latitude,
                candidate_longitude,
            )

            # -------------------------------------------------
            # Same district
            # -------------------------------------------------

            if same_district:

                if distance_km is None:

                    return (
                        0.60,
                        "Same district; "
                        "destination distance unavailable",
                    )

                if distance_km <= 10:

                    return (
                        0.85,
                        "Same district; "
                        f"{distance_km:.1f} km away",
                    )

                if distance_km <= 25:

                    return (
                        0.75,
                        "Same district; "
                        f"{distance_km:.1f} km away",
                    )

                if distance_km <= 50:

                    return (
                        0.65,
                        "Same district; "
                        f"{distance_km:.1f} km away",
                    )

                return (
                    0.60,
                    "Same district; "
                    f"{distance_km:.1f} km away",
                )

            # -------------------------------------------------
            # Different district
            # -------------------------------------------------

            if distance_km is not None:

                if distance_km <= 10:

                    return (
                        0.65,
                        "Nearby different district; "
                        f"{distance_km:.1f} km away",
                    )

                if distance_km <= 25:

                    return (
                        0.55,
                        "Nearby different district; "
                        f"{distance_km:.1f} km away",
                    )

                if distance_km <= 50:

                    return (
                        0.40,
                        "Different district; "
                        f"{distance_km:.1f} km away",
                    )

            return (
                0.00,
                "Different travel area",
            )

        return (
            0.50,
            "Unknown destination preference",
        )

    # =====================================================
    # SEASONALITY ROWS
    # =====================================================

    def get_season_rows(
        self,
        destination_id,
        season,
    ):
        """
        Get seasonality rows for a destination
        and normalized season.
        """

        destination_id = normalize_text(
            destination_id
        )

        season = normalize_season(
            season
        )

        if not destination_id or not season:
            return pd.DataFrame()

        rows = self.seasonality[
            (
                self.seasonality[
                    "destination_id"
                ]
                ==
                destination_id
            )
            &
            (
                self.seasonality[
                    "season_normalized"
                ]
                ==
                season
            )
        ]

        return rows

    # =====================================================
    # SEASON SCORE
    # =====================================================

    def calculate_season_score(
        self,
        destination_id,
        requested_season,
    ):
        """
        Calculate seasonal suitability.

        Base tourism-level scores:

            Peak        -> 0.95
            Very High   -> 0.90
            High        -> 0.85
            Moderate    -> 0.80
            Medium      -> 0.75
            Low-Moderate-> 0.65
            Low         -> 0.55

        Adjustments:

            Severe restriction -> -0.15
            Moderate condition -> -0.05
        """

        requested_season = normalize_season(
            requested_season
        )

        if not requested_season:

            return (
                0.50,
                "No season preference",
            )

        rows = self.get_season_rows(
            destination_id,
            requested_season,
        )

        if rows.empty:

            return (
                0.50,
                "No seasonality data for "
                "requested season",
            )

        row = rows.iloc[0]

        tourism_level = normalize_text(
            row.get(
                "tourism_level",
                "",
            )
        )

        restrictions = normalize_text(
            row.get(
                "major_restrictions",
                "",
            )
        )

        conditions = normalize_text(
            row.get(
                "conditions",
                "",
            )
        )

        activities = normalize_text(
            row.get(
                "activities_available",
                "",
            )
        )

        # =================================================
        # TOURISM LEVEL
        # =================================================

        tourism_scores = {
            "peak": 0.95,
            "very high": 0.90,
            "high": 0.85,
            "moderate": 0.80,
            "medium": 0.75,
            "low-moderate": 0.65,
            "low": 0.55,
        }

        score = 0.65

        for level, level_score in tourism_scores.items():

            if (
                tourism_level == level
                or
                tourism_level.startswith(
                    level + " "
                )
                or
                tourism_level.startswith(
                    level + "("
                )
            ):

                score = level_score
                break

        reasons = [
            f"Season match: {requested_season}"
        ]

        if tourism_level:

            reasons.append(
                f"tourism level: {tourism_level}"
            )

        # =================================================
        # RESTRICTIONS
        # =================================================

        severe_restriction_keywords = [
            "closed",
            "access restricted",
            "access is limited",
            "park access is limited",
            "trails closed",
            "regularly suspended",
            "landslide risk",
            "flooding",
            "heavy flooding",
        ]

        moderate_restriction_keywords = [
            "slippery",
            "muddy",
            "leeches",
            "fog",
            "poor visibility",
            "cold",
            "heavy rain",
            "wet trails",
            "strong wind",
        ]

        combined_text = (
            restrictions
            + " "
            + conditions
        )

        severe_matches = [
            keyword
            for keyword in severe_restriction_keywords
            if keyword in combined_text
        ]

        moderate_matches = [
            keyword
            for keyword in moderate_restriction_keywords
            if keyword in combined_text
        ]

        # =================================================
        # RESTRICTION ADJUSTMENT
        # =================================================

        if severe_matches:

            score -= 0.15

            reasons.append(
                "access/restriction adjustment"
            )

        elif moderate_matches:

            score -= 0.05

            reasons.append(
                "weather-condition adjustment"
            )

        # =================================================
        # OPERATIONAL INFORMATION
        # =================================================

        if activities:

            reasons.append(
                "activities available"
            )

        # =================================================
        # CLAMP
        # =================================================

        score = max(
            0.0,
            min(1.0, score),
        )

        return (
            score,
            "; ".join(reasons),
        )

    # =====================================================
    # DISTANCE SCORE
    # =====================================================

    def calculate_distance_score(
        self,
        attraction_row,
        user_latitude,
        user_longitude,
        max_distance_km=50,
    ):
        """
        Calculate distance between user and attraction.

        Score:

            0 km            -> 1.0
            max distance    -> 0.0
        """

        user_latitude = safe_float(
            user_latitude
        )

        user_longitude = safe_float(
            user_longitude
        )

        if (
            user_latitude is None
            or user_longitude is None
        ):

            return (
                0.50,
                None,
            )

        max_distance_km = safe_float(
            max_distance_km
        )

        if (
            max_distance_km is None
            or max_distance_km <= 0
        ):

            max_distance_km = 50.0

        distance = haversine_distance_km(
            user_latitude,
            user_longitude,
            attraction_row.get(
                "latitude"
            ),
            attraction_row.get(
                "longitude"
            ),
        )

        if distance is None:

            return (
                0.50,
                None,
            )

        if distance >= max_distance_km:

            return (
                0.00,
                distance,
            )

        score = (
            1.0
            -
            (
                distance
                /
                max_distance_km
            )
        )

        return (
            max(
                0.0,
                min(1.0, score),
            ),
            distance,
        )

    # =====================================================
    # DURATION SCORE
    # =====================================================

    def calculate_duration_score(
        self,
        attraction_row,
        preferred_duration_hours,
    ):
        """
        Match attraction visit duration against
        user's preferred duration.

        Exact match -> 1.0

        Larger difference -> lower score.
        """

        preferred_duration_hours = safe_float(
            preferred_duration_hours
        )

        if preferred_duration_hours is None:
            return 0.50

        duration = attraction_row.get(
            "estimated_visit_duration"
        )

        if (
            duration is None
            or pd.isna(duration)
        ):

            duration = attraction_row.get(
                "visit_duration_hours"
            )

        duration = safe_float(
            duration
        )

        if duration is None:
            return 0.50

        difference = (
            duration
            -
            preferred_duration_hours
        )

        score = math.exp(
            -(difference ** 2) / 2
        )

        return max(
            0.0,
            min(1.0, score),
        )

    # =====================================================
    # DESTINATION METADATA MERGE
    # =====================================================

    def add_destination_metadata(
        self,
        results,
    ):
        """
        Add destination-level metadata.

        Adds:

            destination_name
            district_id
            destination_latitude
            destination_longitude
        """

        required_columns = [
            "destination_id",
            "destination_name",
            "district_id",
            "latitude",
            "longitude",
        ]

        available_columns = [
            column
            for column in required_columns
            if column in self.destinations.columns
        ]

        metadata = self.destinations[
            available_columns
        ].copy()

        # =================================================
        # NORMALIZE JOIN KEY
        # =================================================

        if "destination_id" in metadata.columns:

            metadata["destination_id"] = (
                metadata["destination_id"]
                .astype(str)
                .apply(normalize_text)
            )

        if "destination_id" in results.columns:

            results["destination_id"] = (
                results["destination_id"]
                .astype(str)
                .apply(normalize_text)
            )

        # =================================================
        # RENAME DESTINATION COORDINATES
        # =================================================

        metadata = metadata.rename(
            columns={
                "latitude":
                    "destination_latitude",

                "longitude":
                    "destination_longitude",
            },
        )

        # =================================================
        # PREVENT DUPLICATE COLUMNS
        # =================================================

        metadata_columns = [
            "destination_id"
        ]

        if (
            "destination_name" in metadata.columns
            and
            "destination_name" not in results.columns
        ):

            metadata_columns.append(
                "destination_name"
            )

        if "district_id" in metadata.columns:

            metadata_columns.append(
                "district_id"
            )

        if "destination_latitude" in metadata.columns:

            metadata_columns.append(
                "destination_latitude"
            )

        if "destination_longitude" in metadata.columns:

            metadata_columns.append(
                "destination_longitude"
            )

        metadata = metadata[
            list(dict.fromkeys(metadata_columns))
        ]

        # =================================================
        # MERGE
        # =================================================

        results = results.merge(
            metadata,
            on="destination_id",
            how="left",
            suffixes=(
                "",
                "_destination",
            ),
        )

        # =================================================
        # DISTRICT ID CLEANUP
        # =================================================

        if "district_id_destination" in results.columns:

            if "district_id" not in results.columns:

                results.rename(
                    columns={
                        "district_id_destination":
                            "district_id"
                    },
                    inplace=True,
                )

            else:

                existing = (
                    results["district_id"]
                    .astype(str)
                    .replace(
                        {
                            "nan": None,
                            "none": None,
                            "": None,
                        }
                    )
                )

                destination_district = (
                    results[
                        "district_id_destination"
                    ]
                )

                results["district_id"] = (
                    existing
                    .where(
                        existing.notna(),
                        destination_district,
                    )
                )

                results.drop(
                    columns=[
                        "district_id_destination"
                    ],
                    inplace=True,
                )

        # =================================================
        # BACKFILL MISSING ATTRACTION COORDINATES
        # =================================================
        if (
            "latitude" in results.columns
            and "longitude" in results.columns
            and "destination_latitude" in results.columns
            and "destination_longitude" in results.columns
        ):
            lat_series = pd.to_numeric(results["latitude"], errors="coerce")
            lon_series = pd.to_numeric(results["longitude"], errors="coerce")
            dlat_series = pd.to_numeric(results["destination_latitude"], errors="coerce")
            dlon_series = pd.to_numeric(results["destination_longitude"], errors="coerce")
            missing_mask = (
                lat_series.isna()
                | lon_series.isna()
                | ((lat_series == 0) & (lon_series == 0))
            ) & dlat_series.notna() & dlon_series.notna()

            if missing_mask.any():
                lat_filled = lat_series.copy()
                lon_filled = lon_series.copy()
                for idx in results.index[missing_mask]:
                    raw_key = str(
                        results.at[idx, "attraction_id"]
                        if "attraction_id" in results.columns
                        else idx
                    )
                    seed = sum((pos + 1) * ord(ch) for pos, ch in enumerate(raw_key))
                    angle = (seed % 16) * (2.0 * math.pi / 16.0)
                    radius = 0.0012 + ((seed // 16) % 5) * 0.0007
                    lat_filled.at[idx] = round(
                        float(dlat_series.at[idx]) + radius * math.sin(angle), 6
                    )
                    lon_filled.at[idx] = round(
                        float(dlon_series.at[idx]) + radius * math.cos(angle), 6
                    )
                results["latitude"] = lat_filled
                results["longitude"] = lon_filled

        return results

    # =====================================================
    # FINAL RANKING
    # =====================================================

    def rank(
        self,
        interests,
        destination=None,
        season=None,
        user_latitude=None,
        user_longitude=None,
        max_distance_km=50,
        preferred_duration_hours=None,
        top_k=10,
    ):
        """
        Complete multi-factor recommendation pipeline.

        Pipeline:

            User interests
                  ↓
            KNN interest matching
                  ↓
            Destination relevance
                  ↓
            Season suitability
                  ↓
            User-to-attraction distance
                  ↓
            Duration matching
                  ↓
            Weighted final score
                  ↓
            Top-K recommendations
        """

        # =================================================
        # 1. REQUESTED DESTINATION
        # =================================================

        requested_destination = (
            self.get_requested_destination(
                destination,
                latitude=user_latitude,
                longitude=user_longitude,
            )
            if destination
            else None
        )

        if destination and requested_destination is None:
            # Never leave KNN results unfiltered for an unknown requested
            # place: that could return attractions from unrelated districts.
            raise UnsupportedDestinationError(ERROR_MESSAGE)

        req_dest_row = (requested_destination or {}).get("destination")
        req_dest_id = ""
        if req_dest_row is not None and hasattr(req_dest_row, "get"):
            req_dest_id = normalize_text(req_dest_row.get("destination_id", ""))
        is_core_dest = (
            bool(re.fullmatch(r"dest0(?:0[1-9]|[1-6]\d|7[01])", req_dest_id))
            and not bool((requested_destination or {}).get("boundary_matched"))
        )

        # =================================================
        # 2. KNN RECOMMENDATIONS
        # =================================================

        knn_results = self.knn.recommend(
            interests=interests,
            top_k=(
                max(top_k * 5, 50)
                if is_core_dest or requested_destination is None
                else len(self.knn.attractions)
            ),
            core_only=is_core_dest,
        )

        if (
            knn_results is None
            or len(knn_results) == 0
        ):

            return []

        # =================================================
        # 3. CONVERT TO DATAFRAME
        # =================================================

        if isinstance(
            knn_results,
            list,
        ):

            results = pd.DataFrame(
                knn_results
            )

        elif isinstance(
            knn_results,
            pd.DataFrame,
        ):

            results = knn_results.copy()

        else:

            raise TypeError(
                "AttractionKNN.recommend() "
                "must return a list or pandas DataFrame."
            )

        if results.empty:
            return []

        # =================================================
        # 4. ADD DESTINATION METADATA
        # =================================================

        results = self.add_destination_metadata(
            results
        )

        # =================================================
        # 5. FILTER BY REQUESTED DISTRICT
        # =================================================

        if requested_destination is not None:

            requested_district_id = normalize_text(
                requested_destination.get(
                    "district_id",
                    "",
                )
            )

            if (
                requested_district_id
                and
                "district_id" in results.columns
            ):

                results = results[
                    results[
                        "district_id"
                    ]
                    .astype(str)
                    .apply(normalize_text)
                    ==
                    requested_district_id
                ].copy()

            if results.empty:
                return []

        # =================================================
        # 6. CALCULATE RANKING COMPONENTS
        # =================================================

        ranking_rows = []

        for _, row in results.iterrows():

            # ---------------------------------------------
            # INTEREST SCORE
            # ---------------------------------------------

            interest_score = safe_float(
                row.get(
                    "interest_match",
                    row.get(
                        "score",
                        0.0,
                    ),
                )
            )

            if interest_score is None:
                interest_score = 0.0

            interest_score = max(
                0.0,
                min(
                    1.0,
                    interest_score,
                ),
            )

            # ---------------------------------------------
            # DESTINATION SCORE
            # ---------------------------------------------

            (
                destination_score,
                destination_reason,
            ) = self.calculate_destination_score(
                row,
                requested_destination,
            )

            # ---------------------------------------------
            # SEASON SCORE
            # ---------------------------------------------

            (
                season_score,
                season_reason,
            ) = self.calculate_season_score(
                row.get(
                    "destination_id"
                ),
                season,
            )

            # ---------------------------------------------
            # USER → ATTRACTION DISTANCE
            # ---------------------------------------------

            (
                distance_score,
                distance_km,
            ) = self.calculate_distance_score(
                row,
                user_latitude,
                user_longitude,
                max_distance_km,
            )

            # ---------------------------------------------
            # DURATION SCORE
            # ---------------------------------------------

            duration_score = (
                self.calculate_duration_score(
                    row,
                    preferred_duration_hours,
                )
            )

            # ---------------------------------------------
            # FINAL WEIGHTED SCORE
            # ---------------------------------------------

            final_score = (

                WEIGHTS["interest"]
                * interest_score

                +

                WEIGHTS["destination"]
                * destination_score

                +

                WEIGHTS["season"]
                * season_score

                +

                WEIGHTS["distance"]
                * distance_score

                +

                WEIGHTS["duration"]
                * duration_score
            )

            # ---------------------------------------------
            # BUILD RESULT
            # ---------------------------------------------

            result = row.to_dict()

            result["interest_score"] = round(
                interest_score,
                4,
            )

            result["destination_score"] = round(
                destination_score,
                4,
            )

            result["season_score"] = round(
                season_score,
                4,
            )

            result["distance_score"] = round(
                distance_score,
                4,
            )

            result["duration_score"] = round(
                duration_score,
                4,
            )

            result["final_score"] = round(
                final_score,
                4,
            )

            result["destination_reason"] = (
                destination_reason
            )

            result["season_reason"] = (
                season_reason
            )

            result["distance_km"] = (
                round(
                    distance_km,
                    2,
                )
                if distance_km is not None
                else None
            )

            ranking_rows.append(
                result
            )

        # =================================================
        # 7. SORT
        # =================================================

        ranking_rows.sort(
            key=lambda item: (
                item["final_score"],
                item["interest_score"],
                item["destination_score"],
                item["season_score"],
                item["distance_score"],
            ),
            reverse=True,
        )

        # =================================================
        # 8. RETURN TOP-K
        # =================================================

        return ranking_rows[:top_k]


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    ranker = RecommendationRanker()

    test_interests = [
        "food"
    ]

    test_destination = "lalitpur"

    test_season = "autumn"

    test_latitude = 27.6667

    test_longitude = 85.3333

    test_max_distance = 50

    test_duration = 2.0

    test_top_k = 10

    results = ranker.rank(
        interests=test_interests,
        destination=test_destination,
        season=test_season,
        user_latitude=test_latitude,
        user_longitude=test_longitude,
        max_distance_km=test_max_distance,
        preferred_duration_hours=test_duration,
        top_k=test_top_k,
    )

    # =====================================================
    # PRINT RESULTS
    # =====================================================

    print(
        "\n"
        + "=" * 80
    )

    print(
        "SMARTTRIP AI - "
        "MULTI-FACTOR RECOMMENDATION"
    )

    print(
        f"  Interests       : "
        f"{', '.join(test_interests)}"
    )

    print(
        f"  Destination     : "
        f"{test_destination.title()}"
    )

    print(
        f"  Season          : "
        f"{test_season}"
    )

    print(
        f"  User Location   : "
        f"{test_latitude}, "
        f"{test_longitude}"
    )

    print(
        f"  Max Distance    : "
        f"{test_max_distance} km"
    )

    print(
        f"  Duration        : "
        f"{test_duration} hours"
    )

    print(
        "\n"
        + "-" * 80
    )

    if not results:

        print(
            "\nNo recommendations found."
        )

    else:

        for index, result in enumerate(
            results,
            start=1,
        ):

            print(
                f"\n{index}. "
                f"{result.get(
                    'attraction_name',
                    'Unknown'
                )}"
            )

            print(
                f"Category: "
                f"{result.get(
                    'category',
                    'Unknown'
                )}"
            )

            print(
                f"Destination: "
                f"{result.get(
                    'destination_name',
                    result.get(
                        'destination_id',
                        'Unknown'
                    )
                )}"
            )

            print(
                f"Destination ID: "
                f"{result.get(
                    'destination_id',
                    'Unknown'
                )}"
            )

            print(
                f"District: "
                f"{result.get(
                    'district_id',
                    'Unknown'
                )}"
            )

            print(
                f"Matched Interests: "
                f"{result.get(
                    'matched_interests',
                    ''
                )}"
            )

            print(
                f"Interest Score: "
                f"{result['interest_score']:.4f}"
            )

            print(
                f"Destination Score: "
                f"{result['destination_score']:.4f}"
            )

            print(
                f"  → "
                f"{result['destination_reason']}"
            )

            print(
                f"Season Score: "
                f"{result['season_score']:.4f}"
            )

            print(
                f"  → "
                f"{result['season_reason']}"
            )

            print(
                f"Distance Score: "
                f"{result['distance_score']:.4f}"
            )

            if result["distance_km"] is not None:

                print(
                    f"Distance: "
                    f"{result['distance_km']:.2f} km"
                )

            print(
                f"Duration Score: "
                f"{result['duration_score']:.4f}"
            )

            print(
                f"FINAL SCORE: "
                f"{result['final_score']:.4f}"
            )

    print(
        "\n"
        + "=" * 80
    )
