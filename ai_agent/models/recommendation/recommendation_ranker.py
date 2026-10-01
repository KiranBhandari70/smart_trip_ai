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


# =========================================================
# CONFIGURATION
# =========================================================

DATA_DIR = os.path.join(
    AI_AGENT_DIR,
    "data",
    "processed",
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
    Normalize text for matching.
    """

    if value is None:
        return ""

    if pd.isna(value):
        return ""

    value = str(value).strip().lower()

    value = re.sub(r"\s+", " ", value)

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

        Summer / Monsoon
        Monsoon/Summer

            -> monsoon
    """

    if season is None:
        return ""

    if pd.isna(season):
        return ""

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
        Distance in kilometers
        None if any coordinate is missing.
    """

    if any(
        value is None or pd.isna(value)
        for value in [
            lat1,
            lon1,
            lat2,
            lon2,
        ]
    ):
        return None

    try:
        lat1 = float(lat1)
        lon1 = float(lon1)
        lat2 = float(lat2)
        lon2 = float(lon2)
    except (TypeError, ValueError):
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
        * math.cos(lat2_rad)
        * math.sin(delta_lon / 2) ** 2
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

        # -------------------------------------------------
        # Load data
        # -------------------------------------------------

        self.destinations = pd.read_csv(
            DESTINATIONS_FILE
        )

        self.seasonality = pd.read_csv(
            SEASONALITY_FILE
        )

        # -------------------------------------------------
        # Normalize column names
        # -------------------------------------------------

        self.destinations.columns = [
            str(column).strip().lower()
            for column in self.destinations.columns
        ]

        self.seasonality.columns = [
            str(column).strip().lower()
            for column in self.seasonality.columns
        ]

        # -------------------------------------------------
        # Fix old longitude typo
        # -------------------------------------------------

        if "lomgitude" in self.destinations.columns:

            self.destinations.rename(
                columns={
                    "lomgitude": "longitude"
                },
                inplace=True,
            )

        # -------------------------------------------------
        # Normalize destination names
        # -------------------------------------------------

        self.destinations[
            "destination_name_normalized"
        ] = (
            self.destinations[
                "destination_name"
            ]
            .apply(normalize_text)
        )

        # -------------------------------------------------
        # Normalize district IDs
        # -------------------------------------------------

        self.destinations[
            "district_id_normalized"
        ] = (
            self.destinations[
                "district_id"
            ]
            .apply(normalize_text)
        )

        # -------------------------------------------------
        # Normalize seasonality seasons
        # -------------------------------------------------

        self.seasonality[
            "season_normalized"
        ] = (
            self.seasonality[
                "season"
            ]
            .apply(normalize_season)
        )

        # -------------------------------------------------
        # KNN recommender
        # -------------------------------------------------

        self.knn = AttractionKNN()

    # =====================================================
    # DESTINATION MATCHING
    # =====================================================

    def get_requested_destination(
        self,
        destination_name,
    ):
        """
        Find the requested destination.

        Returns:
            One pandas Series representing the destination.
            None if no destination is found.
        """

        if destination_name is None:
            return None

        if pd.isna(destination_name):
            return None

        destination_name = normalize_text(
            destination_name
        )

        if not destination_name:
            return None

        # -------------------------------------------------
        # Exact destination match
        # -------------------------------------------------

        exact = self.destinations[
            self.destinations[
                "destination_name"
            ]
            .astype(str)
            .apply(normalize_text)
            == destination_name
        ]

        if not exact.empty:
            return exact.iloc[0]

        # -------------------------------------------------
        # Partial destination match
        # -------------------------------------------------

        partial = self.destinations[
            self.destinations[
                "destination_name"
            ]
            .astype(str)
            .apply(normalize_text)
            .str.contains(
                destination_name,
                na=False,
                regex=False,
            )
        ]

        if not partial.empty:
            return partial.iloc[0]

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

        Priority:

            Exact destination
                ↓
            Same district + nearby
                ↓
            Different district + nearby
                ↓
            Different travel area

        Scores:

            Exact destination              = 1.00

            Same district:
                <= 10 km                    = 0.85
                <= 25 km                    = 0.75
                <= 50 km                    = 0.65
                > 50 km / no distance      = 0.60

            Different district:
                <= 10 km                    = 0.65
                <= 25 km                    = 0.55
                <= 50 km                    = 0.40
                > 50 km                     = 0.00
        """

        if requested_destination is None:
            return (
                0.50,
                "No destination preference",
            )

        # -------------------------------------------------
        # Candidate destination
        # -------------------------------------------------

        attraction_destination_id = (
            row.get("destination_id")
        )

        requested_destination_id = (
            requested_destination.get(
                "destination_id"
            )
        )

        # -------------------------------------------------
        # Exact destination
        # -------------------------------------------------

        if (
            pd.notna(attraction_destination_id)
            and pd.notna(requested_destination_id)
            and
            str(attraction_destination_id).strip()
            ==
            str(requested_destination_id).strip()
        ):
            return (
                1.00,
                "Exact destination match",
            )

        # -------------------------------------------------
        # District comparison
        # -------------------------------------------------

        attraction_district_id = (
            row.get("district_id")
        )

        requested_district_id = (
            requested_destination.get(
                "district_id"
            )
        )

        same_district = (
            pd.notna(attraction_district_id)
            and
            pd.notna(requested_district_id)
            and
            normalize_text(
                attraction_district_id
            )
            ==
            normalize_text(
                requested_district_id
            )
        )

        # -------------------------------------------------
        # Candidate destination coordinates
        #
        # IMPORTANT:
        # Use destination coordinates here rather than
        # attraction coordinates for destination relevance.
        # -------------------------------------------------

        candidate_lat = row.get(
            "destination_latitude"
        )

        candidate_lon = row.get(
            "destination_longitude"
        )

        requested_lat = requested_destination.get(
            "latitude"
        )

        requested_lon = requested_destination.get(
            "longitude"
        )

        distance_km = haversine_distance_km(
            requested_lat,
            requested_lon,
            candidate_lat,
            candidate_lon,
        )

        # -------------------------------------------------
        # Same district
        # -------------------------------------------------

        if same_district:

            if distance_km is None:
                return (
                    0.60,
                    "Same district; destination distance unavailable",
                )

            if distance_km <= 10:
                return (
                    0.85,
                    f"Same district; {distance_km:.1f} km away",
                )

            if distance_km <= 25:
                return (
                    0.75,
                    f"Same district; {distance_km:.1f} km away",
                )

            if distance_km <= 50:
                return (
                    0.65,
                    f"Same district; {distance_km:.1f} km away",
                )

            return (
                0.60,
                f"Same district; {distance_km:.1f} km away",
            )

        # -------------------------------------------------
        # Different district but geographically nearby
        # -------------------------------------------------

        if distance_km is not None:

            if distance_km <= 10:
                return (
                    0.65,
                    f"Nearby different district; {distance_km:.1f} km away",
                )

            if distance_km <= 25:
                return (
                    0.55,
                    f"Nearby different district; {distance_km:.1f} km away",
                )

            if distance_km <= 50:
                return (
                    0.40,
                    f"Different district; {distance_km:.1f} km away",
                )

        return (
            0.00,
            "Different travel area",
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

        if destination_id is None:
            return pd.DataFrame()

        if season is None:
            return pd.DataFrame()

        if pd.isna(destination_id):
            return pd.DataFrame()

        if pd.isna(season):
            return pd.DataFrame()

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
                .astype(str)
                .str.strip()
                .str.lower()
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
        Calculate seasonal suitability using the actual
        seasonality dataset.

        Tourism level mapping:

            Very High = 1.00
            High      = 0.95
            Peak      = 0.90
            Moderate  = 0.80
            Medium    = 0.80
            Low       = 0.55
            Missing   = 0.65

        Restrictions and weather conditions can reduce
        the score.
        """

        if requested_season is None:
            return (
                0.50,
                "No season preference",
            )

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
                "No seasonality data for requested season",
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

        # -------------------------------------------------
        # Tourism-level base score
        # -------------------------------------------------

        tourism_scores = {
            "peak": 0.90,
            "high": 0.85,
            "moderate": 0.80,
            "medium": 0.75,
            "low-moderate": 0.65,
            "low": 0.55,
        }

        tourism_level = str(tourism_level).strip().lower()

        score = 0.65

        for level, level_score in tourism_scores.items():
            if (
                tourism_level == level
                or tourism_level.startswith(level + " ")
                or tourism_level.startswith(level + "(")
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

        # -------------------------------------------------
        # Restriction keywords
        # -------------------------------------------------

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

        # -------------------------------------------------
        # Restriction adjustment
        # -------------------------------------------------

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

        # -------------------------------------------------
        # Operational confirmation
        # -------------------------------------------------

        if activities:
            reasons.append(
                "activities available"
            )

        # -------------------------------------------------
        # Keep score within [0, 1]
        # -------------------------------------------------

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
        Calculate distance between user's location and
        attraction.

        Haversine:

            0 km          -> 1.0
            max distance  -> 0.0
        """

        if (
            user_latitude is None
            or user_longitude is None
            or pd.isna(user_latitude)
            or pd.isna(user_longitude)
        ):
            return (
                0.50,
                None,
            )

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
        Match attraction visit duration against the user's
        preferred duration.

        Exact match -> 1.0

        Increasing difference -> lower score.
        """

        if preferred_duration_hours is None:
            return 0.50

        duration = attraction_row.get(
            "estimated_visit_duration"
        )

        # Some feature-engineered datasets may instead
        # contain visit_duration_hours.
        if (
            duration is None
            or pd.isna(duration)
        ):
            duration = attraction_row.get(
                "visit_duration_hours"
            )

        if (
            duration is None
            or pd.isna(duration)
        ):
            return 0.50

        try:
            duration = float(duration)
            preferred = float(
                preferred_duration_hours
            )

        except (
            TypeError,
            ValueError,
        ):
            return 0.50

        difference = (
            duration
            -
            preferred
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
        Add destination-level metadata to attraction
        recommendations.

        This allows the ranker to know:

            destination_name
            district_id
            destination latitude
            destination longitude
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

        # -------------------------------------------------
        # Rename coordinates so they do not conflict with
        # attraction coordinates.
        # -------------------------------------------------

        metadata.rename(
            columns={
                "latitude":
                    "destination_latitude",

                "longitude":
                    "destination_longitude",
            },
            inplace=True,
        )

        # -------------------------------------------------
        # Avoid duplicate destination_name if KNN already
        # contains one.
        # -------------------------------------------------

        columns_to_merge = [
            column
            for column in metadata.columns
            if column != "destination_name"
            or "destination_name"
            not in results.columns
        ]

        metadata = metadata[
            columns_to_merge
        ]

        # -------------------------------------------------
        # Merge
        # -------------------------------------------------

        results = results.merge(
            metadata,
            on="destination_id",
            how="left",
            suffixes=(
                "",
                "_destination",
            ),
        )

        # -------------------------------------------------
        # If district_id was already present, prefer the
        # existing valid value.
        # -------------------------------------------------

        if (
            "district_id_destination"
            in results.columns
        ):

            if "district_id" not in results.columns:

                results.rename(
                    columns={
                        "district_id_destination":
                            "district_id"
                    },
                    inplace=True,
                )

            else:

                results["district_id"] = (
                    results["district_id"]
                    .fillna(
                        results[
                            "district_id_destination"
                        ]
                    )
                )

                results.drop(
                    columns=[
                        "district_id_destination"
                    ],
                    inplace=True,
                )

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
        # 1. KNN RECOMMENDATIONS
        # =================================================

        knn_results = self.knn.recommend(
            interests=interests,
            top_k=max(
                top_k * 5,
                50,
            ),
        )

        if (
            knn_results is None
            or len(knn_results) == 0
        ):
            return []

        # -------------------------------------------------
        # KNN currently returns a list of dictionaries.
        # Convert it to DataFrame.
        # -------------------------------------------------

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
        # 2. REQUESTED DESTINATION
        # =================================================

        requested_destination = (
            self.get_requested_destination(
                destination
            )
            if destination
            else None
        )

        # =================================================
        # 3. ADD DESTINATION METADATA
        # =================================================

        results = self.add_destination_metadata(
            results
        )

        # =================================================
        # 4. CALCULATE RANKING COMPONENTS
        # =================================================

        ranking_rows = []

        for _, row in results.iterrows():

            # ---------------------------------------------
            # INTEREST SCORE
            # ---------------------------------------------

            interest_score = float(
                row.get(
                    "interest_match",
                    row.get(
                        "score",
                        0.0,
                    ),
                )
            )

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
            ) = (
                self.calculate_destination_score(
                    row,
                    requested_destination,
                )
            )

            # ---------------------------------------------
            # SEASON SCORE
            # ---------------------------------------------

            (
                season_score,
                season_reason,
            ) = (
                self.calculate_season_score(
                    row.get(
                        "destination_id"
                    ),
                    season,
                )
            )

            # ---------------------------------------------
            # USER → ATTRACTION DISTANCE
            # ---------------------------------------------

            (
                distance_score,
                distance_km,
            ) = (
                self.calculate_distance_score(
                    row,
                    user_latitude,
                    user_longitude,
                    max_distance_km,
                )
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
            # Build final result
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
        # 5. SORT BY FINAL SCORE
        # =================================================

        ranking_rows.sort(
            key=lambda item: item[
                "final_score"
            ],
            reverse=True,
        )

        # =================================================
        # 6. RETURN TOP-K
        # =================================================

        return ranking_rows[:top_k]


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    ranker = RecommendationRanker()

    results = ranker.rank(
        interests=[
            "nature",
            "food",
        ],

        destination="lalitpur",

        season="autumn",

        user_latitude=27.6667,
        user_longitude=85.3333,

        max_distance_km=50,

        preferred_duration_hours=2.0,

        top_k=10,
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
        "=" * 80
    )

    print("\nWeights:")

    for name, weight in WEIGHTS.items():

        print(
            f"  {name:<15}: "
            f"{weight:.2f}"
        )

    print("\nUser Preferences:")

    print(
        "  Interests       : "
        "food"
    )

    print(
        "  Destination     : "
        "Lalitpur"
    )

    print(
        "  Season          : "
        "autumn"
    )

    print(
        "  User Location   : "
        "27.6667, 85.3333"
    )

    print(
        "  Max Distance    : "
        "50 km"
    )

    print(
        "  Duration        : "
        "2.0 hours"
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