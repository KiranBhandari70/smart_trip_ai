# Multi-factor tourist attraction ranking engine (RecommendationRanker) for Smart Trip AI.
# Takes candidate attractions from AttractionKNN and re-ranks them using five weighted factors:
# user interest match (40%), destination/district match (20%), travel season suitability (15%),
# GPS proximity distance (15%), and preferred visit duration fit (10%).

import os
import sys
import math
import re
import pandas as pd


# Resolve the ai_agent root folder and add it to sys.path so model and service imports work.
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

AI_AGENT_DIR = os.path.abspath(
    os.path.join(CURRENT_DIR, "..", "..")
)

if AI_AGENT_DIR not in sys.path:
    sys.path.insert(0, AI_AGENT_DIR)

from models.recommendation.attraction_knn import AttractionKNN
from services.destination_scope import ERROR_MESSAGE, UnsupportedDestinationError


# File paths to the processed districts, destinations, and seasonal weather CSV tables.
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


# Scoring weights used to blend the five recommendation factors (sum equals 1.00).
WEIGHTS = {
    "interest": 0.40,
    "destination": 0.20,
    "season": 0.15,
    "distance": 0.15,
    "duration": 0.10,
}


# Cleans text by lowercasing, stripping outer whitespace, and collapsing repeated spaces.
# Input: any raw value or NaN; Returns: clean lowercase string.
def normalize_text(value):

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


# Maps free-form season labels (including "summer") onto the four standard Nepal travel seasons.
# Input: raw season string; Returns: canonical season string ("autumn", "spring", "winter", or "monsoon").
def normalize_season(season):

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


# Safely converts a value to float, returning None instead of crashing on NaN or invalid text.
# Input: raw numeric or string value; Returns: float or None.
def safe_float(value):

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


# Computes straight-line GPS distance in kilometers between two coordinates using Haversine.
# Inputs: lat1, lon1, lat2, lon2; Returns: distance in km as float, or None if coordinates are missing.
def haversine_distance_km(
    lat1,
    lon1,
    lat2,
    lon2,
):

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

    # Convert latitude and longitude degrees to radians and apply spherical Haversine formula.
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

    a = max(
        0.0,
        min(1.0, a),
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )

    return earth_radius_km * c


# Multi-criteria ranker that combines AttractionKNN retrieval with geographic, seasonal, and duration scoring.
class RecommendationRanker:

    # Loads districts, destinations, and seasonality CSVs, validates columns, and initializes AttractionKNN.
    def __init__(self):


        self.districts = pd.read_csv(
            DISTRICTS_FILE
        )

        self.destinations = pd.read_csv(
            DESTINATIONS_FILE
        )

        self.seasonality = pd.read_csv(
            SEASONALITY_FILE
        )


        # Validate and normalize district IDs and district names.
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


        # Validate destination metadata columns (fixing any typo in longitude header) and normalize text keys.
        self.destinations.columns = [
            normalize_text(column)
            for column in self.destinations.columns
        ]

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


        # Validate seasonality columns and normalize season names for reliable lookup.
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


        # Create the underlying K-Nearest Neighbors attraction model for candidate retrieval.
        self.knn = AttractionKNN()


    # Resolves a user's destination string or GPS coordinates to a known destination or district record.
    # Inputs: destination_name string and optional latitude/longitude.
    # Returns: dictionary describing the matched destination or district, or None if outside trained scope.
    def get_requested_destination(
        self,
        destination_name,
        latitude=None,
        longitude=None,
    ):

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

        # Inner helper that checks whether a longer user query string contains a known trained place name.
        def contained_match(frame, name_column, id_column, result_type):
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


        # Priority 1: exact match against destination names, then partial substring match.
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


        # Priority 2: exact match against district names, then partial district match.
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

        # Priority 3: contained name match or geographic boundary resolution inside trained districts.
        contained_destination = contained_match(
            self.destinations,
            "destination_name_normalized",
            "district_id",
            "destination",
        )
        if contained_destination:
            return contained_destination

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


    # Scores how well a candidate attraction's destination or district matches the requested place.
    # Inputs: candidate attraction row and resolved requested_destination dict.
    # Returns: tuple of (destination_score between 0.0 and 1.0, human-readable reason string).
    def calculate_destination_score(
        self,
        row,
        requested_destination,
    ):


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


        # District-level request: award 1.0 if inside the requested district, or 0.0 if outside.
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


        # Specific destination request: award 1.0 for exact destination, or tiered score by district and km distance.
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


            # Tiered fallback scores for nearby destinations in the same district or adjacent districts.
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


    # Looks up seasonal weather and tourism rows for a given destination_id and travel season.
    # Inputs: destination_id and season string; Returns: matching seasonality DataFrame rows.
    def get_season_rows(
        self,
        destination_id,
        season,
    ):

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


    # Scores how suitable a destination is during the requested travel season.
    # Rewards peak/high tourism seasons and deducts points for severe road/park closures or bad weather.
    # Inputs: destination_id and requested_season; Returns: tuple of (season_score, explanation string).
    def calculate_season_score(
        self,
        destination_id,
        requested_season,
    ):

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


        # Base score table mapping seasonal tourism activity levels from peak (0.95) down to low (0.55).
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


        # Check seasonal restrictions and weather conditions for closures, landslides, or muddy trails.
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


        # Apply a 0.15 penalty for severe access hazards or a 0.05 penalty for moderate weather discomfort.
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


        if activities:

            reasons.append(
                "activities available"
            )


        score = max(
            0.0,
            min(1.0, score),
        )

        return (
            score,
            "; ".join(reasons),
        )


    # Scores how close an attraction is to the traveler's GPS coordinates within max_distance_km.
    # Inputs: attraction_row, user_latitude, user_longitude, and max_distance_km.
    # Returns: tuple of (distance_score from 0.0 to 1.0, distance in km or None).
    def calculate_distance_score(
        self,
        attraction_row,
        user_latitude,
        user_longitude,
        max_distance_km=50,
    ):

        user_latitude = safe_float(
            user_latitude
        )

        user_longitude = safe_float(
            user_longitude
        )

        # Return neutral 0.50 score when user coordinates are not provided.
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

        # Linearly scale proximity from 1.0 (at 0 km) down to 0.0 (at max_distance_km).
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


    # Scores how closely an attraction's visit duration matches the traveler's preferred hours.
    # Uses a smooth Gaussian bell-curve decay exp(-(diff^2) / 2) centered on preferred_duration_hours.
    # Inputs: attraction_row and preferred_duration_hours; Returns: score between 0.0 and 1.0.
    def calculate_duration_score(
        self,
        attraction_row,
        preferred_duration_hours,
    ):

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


    # Enriches candidate attraction rows with destination name, district ID, and fallback GPS coordinates.
    # Input: DataFrame of KNN candidate attractions; Returns: merged DataFrame with destination metadata.
    def add_destination_metadata(
        self,
        results,
    ):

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


        # Normalize destination_id on both tables before merging destination metadata onto attractions.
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


        metadata = metadata.rename(
            columns={
                "latitude":
                    "destination_latitude",

                "longitude":
                    "destination_longitude",
            },
        )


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


        results = results.merge(
            metadata,
            on="destination_id",
            how="left",
            suffixes=(
                "",
                "_destination",
            ),
        )


        # Backfill missing attraction district_id values from the parent destination's district_id.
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

        # Fallback coordinate placement: spread attractions with missing GPS slightly around the destination center.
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


    # Main ranking pipeline: validates destination scope, fetches KNN candidates, filters by district,
    # computes the five sub-scores, blends them using WEIGHTS, and returns the top-K attractions.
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


        # Resolve destination name/coordinates and reject unsupported places outside trained districts.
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
            raise UnsupportedDestinationError(ERROR_MESSAGE)

        # Check whether the resolved destination belongs to the curated core destination set (dest001..dest071).
        req_dest_row = (requested_destination or {}).get("destination")
        req_dest_id = ""
        if req_dest_row is not None and hasattr(req_dest_row, "get"):
            req_dest_id = normalize_text(req_dest_row.get("destination_id", ""))
        is_core_dest = (
            bool(re.fullmatch(r"dest0(?:0[1-9]|[1-6]\d|7[01])", req_dest_id))
            and not bool((requested_destination or {}).get("boundary_matched"))
        )


        # Fetch interest-matching candidate attractions from AttractionKNN.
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


        # Attach destination names, district IDs, and fallback coordinates onto candidate rows.
        results = self.add_destination_metadata(
            results
        )


        # Filter candidates strictly to the requested district when a specific place was requested.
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


        ranking_rows = []

        # Compute interest, destination, season, distance, and duration sub-scores for every candidate.
        for _, row in results.iterrows():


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


            (
                destination_score,
                destination_reason,
            ) = self.calculate_destination_score(
                row,
                requested_destination,
            )


            (
                season_score,
                season_reason,
            ) = self.calculate_season_score(
                row.get(
                    "destination_id"
                ),
                season,
            )


            (
                distance_score,
                distance_km,
            ) = self.calculate_distance_score(
                row,
                user_latitude,
                user_longitude,
                max_distance_km,
            )


            duration_score = (
                self.calculate_duration_score(
                    row,
                    preferred_duration_hours,
                )
            )


            # Combine all five sub-scores using WEIGHTS (40% interest, 20% dest, 15% season, 15% dist, 10% duration).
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


        # Sort ranked attractions highest-first by final score and prioritized sub-score tie-breakers.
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


        return ranking_rows[:top_k]


# Standalone terminal test script demonstrating multi-factor attraction ranking for Lalitpur.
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
