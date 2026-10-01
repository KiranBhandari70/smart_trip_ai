import os
import sys
import math
from typing import Optional, Dict, List, Set

import pandas as pd


# ============================================================
# PYTHON PATH SETUP
# ============================================================

CURRENT_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

AI_AGENT_DIR = os.path.abspath(
    os.path.join(
        CURRENT_DIR,
        "..",
        "..",
    )
)

if AI_AGENT_DIR not in sys.path:
    sys.path.insert(
        0,
        AI_AGENT_DIR,
    )


# ============================================================
# IMPORT RECOMMENDATION RANKER
# ============================================================

from models.recommendation.recommendation_ranker import (
    RecommendationRanker
)

DEFAULT_START_HOUR = 9.0
DEFAULT_END_HOUR = 18.0

DEFAULT_LUNCH_START = 13.0
DEFAULT_LUNCH_END = 14.0

DEFAULT_TRAVEL_SPEED_KMH = 25.0

DEFAULT_MIN_TRAVEL_TIME_HOURS = 0.10

DEFAULT_MAX_ATTRACTIONS_PER_DAY = 6

DEFAULT_MIN_VISIT_DURATION_HOURS = 0.5
DEFAULT_MAX_VISIT_DURATION_HOURS = 4.0
# ============================================================
# HELPERS
# ============================================================

def safe_float(value, default: float = 0.0) -> float:
    """
    Safely convert a value to float.
    """

    if value is None:
        return default

    try:

        if pd.isna(value):
            return default

        return float(value)

    except (TypeError, ValueError):

        return default


def safe_text(value) -> str:
    """
    Safely convert a value to clean text.
    """

    if value is None:
        return ""

    try:

        if pd.isna(value):
            return ""

    except (TypeError, ValueError):
        pass

    return str(value).strip()


def format_time(decimal_hour: float) -> str:
    """
    Convert decimal hour into human-readable time.

    Example:
        9.5 -> 9:30 AM
        13.0 -> 1:00 PM
    """

    decimal_hour = max(
        0.0,
        decimal_hour,
    )

    hour = int(decimal_hour)

    minute = int(
        round(
            (decimal_hour - hour) * 60
        )
    )

    if minute >= 60:

        hour += 1
        minute -= 60

    suffix = "AM" if hour < 12 else "PM"

    display_hour = hour % 12

    if display_hour == 0:
        display_hour = 12

    return (
        f"{display_hour}:"
        f"{minute:02d} "
        f"{suffix}"
    )


def haversine_distance_km(
    lat1,
    lon1,
    lat2,
    lon2,
) -> float:
    """
    Calculate geographic distance between two
    latitude/longitude points using Haversine.
    """

    values = [
        lat1,
        lon1,
        lat2,
        lon2,
    ]

    if any(
        value is None or pd.isna(value)
        for value in values
    ):
        return 0.0

    lat1 = math.radians(
        float(lat1)
    )

    lon1 = math.radians(
        float(lon1)
    )

    lat2 = math.radians(
        float(lat2)
    )

    lon2 = math.radians(
        float(lon2)
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        +
        math.cos(lat1)
        *
        math.cos(lat2)
        *
        math.sin(dlon / 2) ** 2
    )

    a = min(
        1.0,
        max(0.0, a),
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )

    return 6371.0 * c


# ============================================================
# GREEDY SCHEDULER
# ============================================================

class GreedyScheduler:

    def __init__(
        self,
        start_hour: float = DEFAULT_START_HOUR,
        end_hour: float = DEFAULT_END_HOUR,
        lunch_start: float = DEFAULT_LUNCH_START,
        lunch_end: float = DEFAULT_LUNCH_END,
        travel_speed_kmh: float = DEFAULT_TRAVEL_SPEED_KMH,
        max_attractions_per_day: int = DEFAULT_MAX_ATTRACTIONS_PER_DAY,
    ):
        """
        Initialize scheduler configuration.
        """

        self.start_hour = float(
            start_hour
        )

        self.end_hour = float(
            end_hour
        )

        self.lunch_start = float(
            lunch_start
        )

        self.lunch_end = float(
            lunch_end
        )

        self.travel_speed_kmh = max(
            float(travel_speed_kmh),
            1.0,
        )

        self.max_attractions_per_day = max(
            int(max_attractions_per_day),
            1,
        )

    # ========================================================
    # VISIT DURATION
    # ========================================================

    def get_visit_duration(
    self,
    attraction: pd.Series,) -> float:
        """
        Extract visit duration from attraction data.

        Supported fields:
            visit_duration_hours
            estimated_visit_duration_hours
            estimated_visit_duration
            duration_hours
        """

        possible_columns = [
            "visit_duration_hours",
            "estimated_visit_duration_hours",
            "estimated_visit_duration",
            "duration_hours",
        ]

        for column in possible_columns:

            if column not in attraction.index:
                continue

            value = attraction[column]

            if value is None:
                continue

            if isinstance(value, str):

                text = value.lower().strip()

                if not text:
                    continue

                try:

                    # Example:
                    # "30 minutes"
                    if "minute" in text:

                        number = float(
                            text.split()[0]
                        )

                        duration = number / 60.0

                        return max(
                            DEFAULT_MIN_VISIT_DURATION_HOURS,
                            min(
                                DEFAULT_MAX_VISIT_DURATION_HOURS,
                                duration,
                            ),
                        )

                    # Example:
                    # "2 hours"
                    number = float(
                        text.split()[0]
                    )

                    duration = number

                    return max(
                        DEFAULT_MIN_VISIT_DURATION_HOURS,
                        min(
                            DEFAULT_MAX_VISIT_DURATION_HOURS,
                            duration,
                        ),
                    )

                except (
                    ValueError,
                    IndexError,
                ):
                    continue

            numeric_value = safe_float(
                value,
                0.0,
            )

            if numeric_value > 0:

                duration = numeric_value

                return max(
                    DEFAULT_MIN_VISIT_DURATION_HOURS,
                    min(
                        DEFAULT_MAX_VISIT_DURATION_HOURS,
                        duration,
                    ),
                )

        return DEFAULT_MIN_VISIT_DURATION_HOURS

    # ========================================================
    # TRAVEL DISTANCE
    # ========================================================

    def calculate_distance(
        self,
        current_location: Dict,
        attraction: pd.Series,
    ) -> float:
        """
        Calculate distance from current location
        to candidate attraction.
        """

        current_lat = safe_float(
            current_location.get("latitude"),
            None,
        )

        current_lon = safe_float(
            current_location.get("longitude"),
            None,
        )

        attraction_lat = safe_float(
            attraction.get("latitude"),
            None,
        )

        attraction_lon = safe_float(
            attraction.get("longitude"),
            None,
        )

        if any(
            value is None
            for value in [
                current_lat,
                current_lon,
                attraction_lat,
                attraction_lon,
            ]
        ):
            return 0.0

        return haversine_distance_km(
            current_lat,
            current_lon,
            attraction_lat,
            attraction_lon,
        )

    # ========================================================
    # TRAVEL TIME
    # ========================================================

    def calculate_travel_time(
        self,
        distance_km: float,
    ) -> float:
        """
        Estimate travel time from geographic distance.

        This is intentionally simple.

        Later:
            transportation/route_matrix.py
            or Google Routes integration
        can replace this estimate.
        """

        if distance_km <= 0:

            return DEFAULT_MIN_TRAVEL_TIME_HOURS

        travel_time = (
            distance_km /
            self.travel_speed_kmh
        )

        return max(
            travel_time,
            DEFAULT_MIN_TRAVEL_TIME_HOURS,
        )

    # ========================================================
    # MATCHED INTERESTS
    # ========================================================

    def get_matched_interests(
        self,
        attraction: pd.Series,
    ) -> List[str]:
        """
        Extract matched interests generated by KNN.
        """

        value = attraction.get(
            "matched_interests",
            [],
        )

        if isinstance(value, list):
            return value

        if isinstance(value, tuple):
            return list(value)

        if isinstance(value, set):
            return list(value)

        if isinstance(value, str):

            text = value.strip()

            if not text:
                return []

            text = text.strip(
                "[]"
            )

            if not text:
                return []

            return [
                item.strip().strip(
                    "'\""
                )
                for item in text.split(",")
                if item.strip()
            ]

        return []

    # ========================================================
    # RECOMMENDATION SCORE
    # ========================================================

    def get_recommendation_score(
        self,
        attraction: pd.Series,
    ) -> float:
        """
        Read final recommendation score.

        Supports both:
            final_score
            score
        """

        if "final_score" in attraction.index:

            return safe_float(
                attraction.get(
                    "final_score"
                )
            )

        if "score" in attraction.index:

            return safe_float(
                attraction.get("score")
            )

        return 0.0

    # ========================================================
    # INTEREST DIVERSITY
    # ========================================================

    def calculate_diversity_bonus(
        self,
        attraction: pd.Series,
        used_interests: Set[str],
    ) -> float:
        """
        Reward attractions that introduce interests
        not yet represented in the current day.
        """

        interests = set(
            self.get_matched_interests(
                attraction
            )
        )

        if not interests:
            return 0.0

        new_interests = (
            interests -
            used_interests
        )

        return min(
            len(new_interests) * 0.05,
            0.15,
        )

    # ========================================================
    # CANDIDATE SCORE
    # ========================================================

    def calculate_greedy_score(
        self,
        attraction: pd.Series,
        travel_time_hours: float,
        used_interests: Set[str],
    ) -> float:
        """
        Calculate utility used by the greedy scheduler.

        Higher is better.

        Formula:

            recommendation score
            + interest diversity bonus
            - travel penalty
        """

        recommendation_score = (
            self.get_recommendation_score(
                attraction
            )
        )

        diversity_bonus = (
            self.calculate_diversity_bonus(
                attraction,
                used_interests,
            )
        )

        travel_penalty = (
            travel_time_hours * 0.10
        )

        return (
            recommendation_score
            + diversity_bonus
            - travel_penalty
        )

    # ========================================================
    # LUNCH HANDLING
    # ========================================================

    def move_past_lunch(
        self,
        current_time: float,
    ) -> float:
        """
        Move scheduling time past lunch period
        when necessary.
        """

        if (
            current_time >= self.lunch_start
            and current_time < self.lunch_end
        ):

            return self.lunch_end

        return current_time

    # ========================================================
    # CANDIDATE SELECTION
    # ========================================================

    def select_next_attraction(
        self,
        candidates: pd.DataFrame,
        current_location: Dict,
        current_time: float,
        used_ids: Set[str],
        used_interests: Set[str],
        attractions_today: int,
    ) -> Optional[Dict]:
        """
        Select the highest-utility feasible attraction.
        """

        if (
            attractions_today
            >= self.max_attractions_per_day
        ):
            return None

        current_time = self.move_past_lunch(
            current_time
        )

        remaining_time = (
            self.end_hour -
            current_time
        )

        if remaining_time <= 0:
            return None

        best = None

        for index, attraction in candidates.iterrows():

            attraction_id = safe_text(
                attraction.get(
                    "attraction_id"
                )
            )

            if attraction_id in used_ids:
                continue

            visit_duration = (
                self.get_visit_duration(
                    attraction
                )
            )

            distance_km = (
                self.calculate_distance(
                    current_location,
                    attraction,
                )
            )

            travel_time = (
                self.calculate_travel_time(
                    distance_km
                )
            )

            total_time = (
                travel_time +
                visit_duration
            )

            if total_time > remaining_time:
                continue

            score = (
                self.calculate_greedy_score(
                    attraction,
                    travel_time,
                    used_interests,
                )
            )

            candidate = {
                "index": index,
                "attraction": attraction,
                "score": score,
                "distance_km": distance_km,
                "travel_time_hours":
                    travel_time,
                "visit_duration_hours":
                    visit_duration,
            }

            if (
                best is None
                or candidate["score"]
                > best["score"]
            ):
                best = candidate

        return best

    # ========================================================
    # BUILD DAY
    # ========================================================

    def build_day(
        self,
        candidates: pd.DataFrame,
        day_number: int,
        start_location: Dict,
        used_ids: Set[str],
    ) -> Dict:
        """
        Build one complete day greedily.
        """

        current_time = (
            self.start_hour
        )

        current_location = (
            start_location.copy()
        )

        used_interests = set()

        itinerary_items = []

        total_distance = 0.0
        total_travel_time = 0.0
        total_visit_time = 0.0

        while True:

            current_time = (
                self.move_past_lunch(
                    current_time
                )
            )

            if current_time >= self.end_hour:
                break

            selected = (
                self.select_next_attraction(
                    candidates=candidates,
                    current_location=current_location,
                    current_time=current_time,
                    used_ids=used_ids,
                    used_interests=used_interests,
                    attractions_today=len(
                        itinerary_items
                    ),
                )
            )

            if selected is None:
                break

            attraction = (
                selected["attraction"]
            )

            distance_km = (
                selected["distance_km"]
            )

            travel_time = (
                selected["travel_time_hours"]
            )

            visit_duration = (
                selected["visit_duration_hours"]
            )

            # ----------------------------------------------
            # TRAVEL
            # ----------------------------------------------

            arrival_time = (
                current_time +
                travel_time
            )

            # ----------------------------------------------
            # VISIT
            # ----------------------------------------------

            visit_start = arrival_time

            visit_end = (
                visit_start +
                visit_duration
            )

            if visit_end > self.end_hour:
                break

            attraction_id = safe_text(
                attraction.get(
                    "attraction_id"
                )
            )

            matched_interests = (
                self.get_matched_interests(
                    attraction
                )
            )

            item = {
                "order":
                    len(itinerary_items) + 1,

                "attraction_id":
                    attraction_id,

                "attraction_name":
                    safe_text(
                        attraction.get(
                            "attraction_name"
                        )
                    ),

                "category":
                    safe_text(
                        attraction.get(
                            "category"
                        )
                    ),

                "destination_id":
                    safe_text(
                        attraction.get(
                            "destination_id"
                        )
                    ),

                "destination_name":
                    safe_text(
                        attraction.get(
                            "destination_name"
                        )
                    ),

                "matched_interests":
                    matched_interests,

                "recommendation_score":
                    round(
                        self.get_recommendation_score(
                            attraction
                        ),
                        4,
                    ),

                "distance_from_previous_km":
                    round(
                        distance_km,
                        2,
                    ),

                "travel_time_hours":
                    round(
                        travel_time,
                        2,
                    ),

                "visit_duration_hours":
                    round(
                        visit_duration,
                        2,
                    ),

                "start_time":
                    format_time(
                        visit_start
                    ),

                "end_time":
                    format_time(
                        visit_end
                    ),

                "latitude":
                    safe_float(
                        attraction.get(
                            "latitude"
                        ),
                        None,
                    ),

                "longitude":
                    safe_float(
                        attraction.get(
                            "longitude"
                        ),
                        None,
                    ),
            }

            itinerary_items.append(
                item
            )

            used_ids.add(
                attraction_id
            )

            used_interests.update(
                matched_interests
            )

            total_distance += (
                distance_km
            )

            total_travel_time += (
                travel_time
            )

            total_visit_time += (
                visit_duration
            )

            current_time = visit_end

            current_location = {
                "latitude":
                    attraction.get(
                        "latitude"
                    ),

                "longitude":
                    attraction.get(
                        "longitude"
                    ),
            }

        return {
            "day":
                day_number,

            "items":
                itinerary_items,

            "total_attractions":
                len(itinerary_items),

            "total_distance_km":
                round(
                    total_distance,
                    2,
                ),

            "total_travel_time_hours":
                round(
                    total_travel_time,
                    2,
                ),

            "total_visit_time_hours":
                round(
                    total_visit_time,
                    2,
                ),

            "interests_covered":
                sorted(
                    used_interests
                ),
        }

    # ========================================================
    # MAIN SCHEDULER
    # ========================================================

    def schedule(
        self,
        ranked_attractions: pd.DataFrame,
        number_of_days: int,
        start_latitude: Optional[float] = None,
        start_longitude: Optional[float] = None,
    ) -> Dict:
        """
        Generate a complete multi-day itinerary.

        Parameters
        ----------
        ranked_attractions:
            DataFrame produced by RecommendationRanker.

        number_of_days:
            Number of travel days.

        start_latitude:
            Starting latitude.

        start_longitude:
            Starting longitude.
        """

        if ranked_attractions is None:

            return {
                "success": False,
                "message":
                    "No ranked attractions available.",
                "days": [],
            }


        # RecommendationRanker currently returns a list.
        # Convert it to a DataFrame before scheduling.
        if isinstance(
            ranked_attractions,
            list,
        ):

            if not ranked_attractions:

                return {
                    "success": False,
                    "message":
                        "No ranked attractions available.",
                    "days": [],
                }

            ranked_attractions = pd.DataFrame(
                ranked_attractions
            )


        if ranked_attractions.empty:

            return {
                "success": False,
                "message":
                    "No ranked attractions available.",
                "days": [],
            }

        if ranked_attractions.empty:

            return {
                "success": False,
                "message":
                    "No ranked attractions available.",
                "days": [],
            }

        number_of_days = max(
            int(number_of_days),
            1,
        )

        candidates = (
            ranked_attractions.copy()
        )

        # ----------------------------------------------
        # Remove duplicates.
        # ----------------------------------------------

        if "attraction_id" in candidates.columns:

            candidates = (
                candidates.drop_duplicates(
                    subset=[
                        "attraction_id"
                    ]
                )
            )

        candidates = (
            candidates.reset_index(
                drop=True
            )
        )

        # ----------------------------------------------
        # Ensure recommendation score.
        # ----------------------------------------------

        if (
            "final_score"
            not in candidates.columns
        ):

            if "score" in candidates.columns:

                candidates[
                    "final_score"
                ] = candidates[
                    "score"
                ]

            else:

                candidates[
                    "final_score"
                ] = 0.0

        # ----------------------------------------------
        # Sort by recommendation score.
        # ----------------------------------------------

        candidates = (
            candidates.sort_values(
                by="final_score",
                ascending=False,
            )
        )

        # ----------------------------------------------
        # Starting location.
        # ----------------------------------------------

        if (
            start_latitude is not None
            and start_longitude is not None
        ):

            starting_location = {
                "latitude":
                    float(
                        start_latitude
                    ),

                "longitude":
                    float(
                        start_longitude
                    ),
            }

        else:

            first = candidates.iloc[0]

            starting_location = {
                "latitude":
                    safe_float(
                        first.get(
                            "latitude"
                        ),
                        None,
                    ),

                "longitude":
                    safe_float(
                        first.get(
                            "longitude"
                        ),
                        None,
                    ),
            }

        # ----------------------------------------------
        # Generate days.
        # ----------------------------------------------

        used_ids = set()

        days = []

        for day_number in range(
            1,
            number_of_days + 1,
        ):

            if len(used_ids) >= len(
                candidates
            ):
                break

            day = self.build_day(
                candidates=candidates,
                day_number=day_number,
                start_location=starting_location,
                used_ids=used_ids,
            )

            days.append(day)

            # Start each day from the user's
            # original starting point.
            #
            # Later accommodation/transportation
            # services can replace this behavior.
            #
            starting_location = {
                "latitude":
                    start_latitude
                    if start_latitude is not None
                    else starting_location.get(
                        "latitude"
                    ),

                "longitude":
                    start_longitude
                    if start_longitude is not None
                    else starting_location.get(
                        "longitude"
                    ),
            }

        # ----------------------------------------------
        # Summary.
        # ----------------------------------------------

        total_attractions = sum(
            day[
                "total_attractions"
            ]
            for day in days
        )

        total_distance = sum(
            day[
                "total_distance_km"
            ]
            for day in days
        )

        total_travel_time = sum(
            day[
                "total_travel_time_hours"
            ]
            for day in days
        )

        total_visit_time = sum(
            day[
                "total_visit_time_hours"
            ]
            for day in days
        )

        return {
            "success": True,

            "number_of_days":
                len(days),

            "days":
                days,

            "total_attractions":
                total_attractions,

            "total_distance_km":
                round(
                    total_distance,
                    2,
                ),

            "total_travel_time_hours":
                round(
                    total_travel_time,
                    2,
                ),

            "total_visit_time_hours":
                round(
                    total_visit_time,
                    2,
                ),

            "unused_candidates":
                max(
                    len(candidates)
                    - len(used_ids),
                    0,
                ),
        }


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    from models.recommendation.recommendation_ranker import (
        RecommendationRanker
    )

    print()
    print("=" * 80)
    print("SMARTTRIP AI - GREEDY ITINERARY SCHEDULER")
    print("=" * 80)

    # --------------------------------------------------------
    # USER INPUT
    # --------------------------------------------------------

    interests = [
        "culture",
        "heritage",
    ]

    destination = "Lalitpur"

    season = "autumn"

    user_latitude = 27.6667
    user_longitude = 85.3333

    max_distance_km = 50

    preferred_duration_hours = 2.0

    number_of_days = 2

    top_k = 20

    # --------------------------------------------------------
    # RECOMMENDATION
    # --------------------------------------------------------

    print()
    print("Generating recommendations...")

    ranker = RecommendationRanker()

    ranked = ranker.rank(
        interests=interests,
        destination=destination,
        season=season,
        user_latitude=user_latitude,
        user_longitude=user_longitude,
        max_distance_km=max_distance_km,
        preferred_duration_hours=
            preferred_duration_hours,
        top_k=top_k,
    )

    print(
        f"Candidates received: "
        f"{len(ranked)}"
    )

    # --------------------------------------------------------
    # SCHEDULER
    # --------------------------------------------------------

    scheduler = GreedyScheduler()

    itinerary = scheduler.schedule(
        ranked_attractions=ranked,
        number_of_days=number_of_days,
        start_latitude=user_latitude,
        start_longitude=user_longitude,
    )

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    print()
    print("=" * 80)
    print("GENERATED ITINERARY")
    print("=" * 80)

    if not itinerary["success"]:

        print(
            itinerary["message"]
        )

        raise SystemExit(1)

    for day in itinerary["days"]:

        print()
        print(
            f"DAY {day['day']}"
        )

        print("-" * 80)

        for item in day["items"]:

            print(
                f"{item['order']}. "
                f"{item['attraction_name']}"
            )

            print(
                f"   Time       : "
                f"{item['start_time']} - "
                f"{item['end_time']}"
            )

            print(
                f"   Category   : "
                f"{item['category']}"
            )

            print(
                f"   Interests  : "
                f"{', '.join(item['matched_interests'])}"
            )

            print(
                f"   Score      : "
                f"{item['recommendation_score']}"
            )

            print(
                f"   Visit      : "
                f"{item['visit_duration_hours']} h"
            )

            print(
                f"   Travel     : "
                f"{item['distance_from_previous_km']} km"
            )

            print(
                f"   Travel time: "
                f"{item['travel_time_hours']} h"
            )

            print()

        print(
            f"Attractions : "
            f"{day['total_attractions']}"
        )

        print(
            f"Visit time  : "
            f"{day['total_visit_time_hours']} h"
        )

        print(
            f"Travel time : "
            f"{day['total_travel_time_hours']} h"
        )

        print(
            f"Distance    : "
            f"{day['total_distance_km']} km"
        )

        print(
            f"Interests   : "
            f"{', '.join(day['interests_covered'])}"
        )

    print()
    print("=" * 80)
    print("ITINERARY SUMMARY")
    print("=" * 80)

    print(
        f"Days              : "
        f"{itinerary['number_of_days']}"
    )

    print(
        f"Total attractions : "
        f"{itinerary['total_attractions']}"
    )

    print(
        f"Total visit time  : "
        f"{itinerary['total_visit_time_hours']} h"
    )

    print(
        f"Total travel time : "
        f"{itinerary['total_travel_time_hours']} h"
    )

    print(
        f"Total distance    : "
        f"{itinerary['total_distance_km']} km"
    )

    print(
        f"Unused candidates : "
        f"{itinerary['unused_candidates']}"
    )

    print()
    print("=" * 80)
    print("GREEDY SCHEDULER COMPLETE")
    print("=" * 80)