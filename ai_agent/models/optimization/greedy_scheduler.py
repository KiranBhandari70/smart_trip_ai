"""
SmartTrip AI - Greedy Itinerary Scheduler

Responsibilities:
    1. Receive ranked attractions.
    2. Preserve ALL selected attractions.
    3. Distribute attractions across requested days.
    4. Create an initial chronological schedule.
    5. Provide day sizes for downstream GA optimization.

IMPORTANT:
    This scheduler must NOT silently remove recommended attractions.

    Previous behavior:
        attraction doesn't fit -> continue -> attraction lost

    New behavior:
        all attractions are allocated first
        -> days are created
        -> scheduling is performed
        -> GA receives the complete attraction set
"""

import os
import sys
import math
import heapq

from typing import Optional, Dict, List, Set, Any

import pandas as pd


# ============================================================================
# PROJECT PATH
# ============================================================================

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


# ============================================================================
# CONFIGURATION
# ============================================================================

DEFAULT_START_HOUR = 9.0
DEFAULT_END_HOUR = 18.0

DEFAULT_LUNCH_START = 13.0
DEFAULT_LUNCH_END = 14.0

DEFAULT_TRAVEL_SPEED_KMH = 25.0
DEFAULT_MIN_TRAVEL_TIME_HOURS = 0.10

DEFAULT_MIN_VISIT_DURATION_HOURS = 0.5
DEFAULT_MAX_VISIT_DURATION_HOURS = 4.0

DEFAULT_MAX_ATTRACTIONS_PER_DAY = 6


# ============================================================================
# HELPERS
# ============================================================================

def safe_float(
    value: Any,
    default: float = 0.0,
):
    """
    Safely convert a value to float.
    """

    if value is None:
        return default

    try:

        if isinstance(value, str):
            value = value.replace(",", "").strip()

        return float(value)

    except (
        TypeError,
        ValueError,
    ):
        return default


def safe_text(
    value: Any,
) -> str:
    """
    Safely convert a value to string.
    """

    if value is None:
        return ""

    try:

        if pd.isna(value):
            return ""

    except (
        TypeError,
        ValueError,
    ):
        pass

    return str(value).strip()


def format_time(
    decimal_hour: float,
) -> str:
    """
    Convert decimal hour to readable time.

    Example:
        9.0  -> 9:00 AM
        13.5 -> 1:30 PM
    """

    decimal_hour = max(
        0.0,
        float(decimal_hour),
    )

    hour = int(
        decimal_hour
    )

    minute = int(
        round(
            (
                decimal_hour
                - hour
            )
            * 60
        )
    )

    if minute >= 60:

        hour += 1
        minute -= 60

    suffix = (
        "AM"
        if hour < 12
        else "PM"
    )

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
    Calculate Haversine distance.
    """

    try:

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

    except (
        TypeError,
        ValueError,
    ):

        return 0.0

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(
            dlat / 2
        ) ** 2
        +
        math.cos(lat1)
        *
        math.cos(lat2)
        *
        math.sin(
            dlon / 2
        ) ** 2
    )

    a = max(
        0.0,
        min(
            1.0,
            a,
        ),
    )

    c = (
        2
        * math.atan2(
            math.sqrt(a),
            math.sqrt(
                1 - a
            ),
        )
    )

    return 6371.0 * c


# ============================================================================
# GREEDY SCHEDULER
# ============================================================================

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

        if int(max_attractions_per_day) <= 0:
            raise ValueError("max_attractions_per_day must be greater than zero.")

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

    # ========================================================================
    # VISIT DURATION
    # ========================================================================

    def get_visit_duration(
        self,
        attraction,
    ) -> float:
        """
        Get attraction visit duration.
        """

        possible_columns = [
            "visit_duration_hours",
            "estimated_visit_duration_hours",
            "estimated_visit_duration",
            "duration_hours",
        ]

        for column in possible_columns:
            try:
                value = attraction.get(column)
            except AttributeError:
                continue

            if value is None:
                continue

            if isinstance(
                value,
                str,
            ):

                text = value.lower().strip()

                if not text:
                    continue

                try:

                    number = float(
                        text.split()[0]
                    )

                    if "minute" in text:

                        duration = (
                            number / 60.0
                        )

                    else:

                        duration = number

                except (
                    ValueError,
                    IndexError,
                ):
                    continue

            else:

                duration = safe_float(
                    value,
                    0.0,
                )

            if duration > 0:

                return max(
                    DEFAULT_MIN_VISIT_DURATION_HOURS,
                    min(
                        DEFAULT_MAX_VISIT_DURATION_HOURS,
                        duration,
                    ),
                )

        return DEFAULT_MIN_VISIT_DURATION_HOURS

    # ========================================================================
    # SCORE
    # ========================================================================

    def get_recommendation_score(
        self,
        attraction,
    ) -> float:
        """
        Get recommendation score.
        """

        for key in (
            "final_score",
            "recommendation_score",
            "score",
            "rank_score",
        ):

            try:
                if key in attraction.index:

                    return safe_float(
                        attraction.get(key),
                        0.0,
                    )

            except AttributeError:

                value = attraction.get(
                    key
                )

                if value is not None:

                    return safe_float(
                        value,
                        0.0,
                    )

        return 0.0

    # ========================================================================
    # INTERESTS
    # ========================================================================

    def get_matched_interests(
        self,
        attraction,
    ) -> List[str]:
        """
        Get matched interests.
        """

        value = attraction.get(
            "matched_interests",
            [],
        )

        if isinstance(
            value,
            list,
        ):
            return value

        if isinstance(
            value,
            tuple,
        ):
            return list(value)

        if isinstance(
            value,
            set,
        ):
            return list(value)

        if isinstance(
            value,
            str,
        ):

            text = value.strip()

            if not text:
                return []

            text = text.strip(
                "[]"
            )

            return [
                item.strip()
                .strip("'\"")
                for item in text.split(",")
                if item.strip()
            ]

        return []

    # ========================================================================
    # DISTANCE
    # ========================================================================

    def calculate_distance(
        self,
        current_location: Dict,
        attraction,
    ) -> float:
        """
        Calculate distance from current location.
        """

        current_lat = current_location.get(
            "latitude"
        )

        current_lon = current_location.get(
            "longitude"
        )

        attraction_lat = attraction.get(
            "latitude"
        )

        attraction_lon = attraction.get(
            "longitude"
        )

        if any(
            value is None
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            for value in (
                safe_float(current_lat, None),
                safe_float(current_lon, None),
                safe_float(attraction_lat, None),
                safe_float(attraction_lon, None),
            )
        ):

            return 0.0

        return haversine_distance_km(
            current_lat,
            current_lon,
            attraction_lat,
            attraction_lon,
        )

    # ========================================================================
    # TRAVEL TIME
    # ========================================================================

    def calculate_travel_time(
        self,
        distance_km: float,
    ) -> float:
        """
        Calculate travel time.
        """

        if distance_km <= 0:

            return (
                DEFAULT_MIN_TRAVEL_TIME_HOURS
            )

        return max(
            distance_km
            / self.travel_speed_kmh,
            DEFAULT_MIN_TRAVEL_TIME_HOURS,
        )

    # ========================================================================
    # NORMALIZE DATAFRAME
    # ========================================================================

    def _normalize_candidates(
        self,
        ranked_attractions,
    ) -> pd.DataFrame:
        """
        Normalize ranked attractions to DataFrame.
        """

        if ranked_attractions is None:

            return pd.DataFrame()

        if isinstance(
            ranked_attractions,
            list,
        ):

            if not ranked_attractions:
                return pd.DataFrame()

            ranked_attractions = (
                pd.DataFrame(
                    ranked_attractions
                )
            )

        if not isinstance(
            ranked_attractions,
            pd.DataFrame,
        ):

            try:

                ranked_attractions = (
                    pd.DataFrame(
                        ranked_attractions
                    )
                )

            except Exception:

                return pd.DataFrame()

        if ranked_attractions.empty:

            return ranked_attractions

        candidates = (
            ranked_attractions.copy()
        )

        # ----------------------------------------------------
        # Remove duplicate attraction IDs only.
        # ----------------------------------------------------

        if (
            "attraction_id"
            in candidates.columns
        ):

            candidates = (
                candidates.drop_duplicates(
                    subset=[
                        "attraction_id"
                    ],
                    keep="first",
                )
            )

        # ----------------------------------------------------
        # Ensure score.
        # ----------------------------------------------------

        if (
            "final_score"
            not in candidates.columns
        ):

            if (
                "recommendation_score"
                in candidates.columns
            ):

                candidates[
                    "final_score"
                ] = candidates[
                    "recommendation_score"
                ]

            elif (
                "score"
                in candidates.columns
            ):

                candidates[
                    "final_score"
                ] = candidates[
                    "score"
                ]

            else:

                candidates[
                    "final_score"
                ] = 0.0

        # ----------------------------------------------------
        # Sort by recommendation score.
        # ----------------------------------------------------

        candidates = (
            candidates.sort_values(
                by="final_score",
                ascending=False,
            )
        )

        candidates = (
            candidates.reset_index(
                drop=True
            )
        )

        return candidates

    # ========================================================================
    # DISTRIBUTE ALL ATTRACTIONS
    # ========================================================================

    def _distribute_attractions(
    self,
    candidates: pd.DataFrame,
    number_of_days: int,
    ) -> List[int]:
        """Distribute candidates without exceeding the requested days."""

        total = len(candidates)
        requested_days = int(number_of_days)

        if requested_days <= 0:
            raise ValueError("number_of_days must be greater than zero.")

        if total == 0:
            return []

        capacity = requested_days * self.max_attractions_per_day

        if total > capacity:
            raise ValueError(
                f"Cannot schedule {total} attractions across "
                f"{requested_days} days with a limit of "
                f"{self.max_attractions_per_day} attractions per day. "
                f"Maximum capacity is {capacity}. Reduce top_k or "
                "increase the configured daily attraction limit."
            )

        base, remainder = divmod(total, requested_days)

        sizes = [
            base + (1 if day_index < remainder else 0)
            for day_index in range(requested_days)
        ]

        return [size for size in sizes if size > 0]
    # ========================================================================
    # CREATE DAY CANDIDATES
    # ========================================================================

    def _create_day_candidates(
        self,
        candidates: pd.DataFrame,
        day_sizes: List[int],
    ) -> List[
        List[pd.Series]
    ]:
        """
        Assign every candidate to exactly one day.

        High-score attractions are distributed in a round-robin
        pattern instead of placing all high-score items on Day 1.
        """

        rows = [
            candidates.iloc[index]
            for index in range(
                len(candidates)
            )
        ]

        days = [
            []
            for _ in day_sizes
        ]

        day_index = 0

        for row in rows:

            # Find next day with capacity.
            attempts = 0

            while (
                attempts
                < len(days)
                and len(
                    days[day_index]
                )
                >= day_sizes[day_index]
            ):

                day_index = (
                    day_index + 1
                ) % len(days)

                attempts += 1

            if attempts >= len(days):

                raise RuntimeError(
                    "Unable to allocate "
                    "attraction to a day."
                )

            days[
                day_index
            ].append(row)

            day_index = (
                day_index + 1
            ) % len(days)

        return days

    def _candidate_id(self, attraction) -> str:
        return (
            safe_text(attraction.get("attraction_id"))
            or safe_text(attraction.get("id"))
            or safe_text(attraction.get("attraction_name"))
        )

    def _allocate_feasible_candidates(
        self,
        candidates: pd.DataFrame,
        number_of_days: int,
        start_location: Dict[str, Any],
        beam_width: int = 64,
    ) -> List[List[Any]]:
        """Place all candidates using bounded, feasible insertion search."""
        rows = [candidates.iloc[i] for i in range(len(candidates))]
        rows.sort(
            key=lambda row: (
                -self.get_visit_duration(row),
                -self.get_recommendation_score(row),
                self._candidate_id(row),
            )
        )
        empty = [[] for _ in range(number_of_days)]
        schedule_cache = {}

        def evaluate(day_rows, day_number):
            if not day_rows:
                return {
                    "total_distance_km": 0.0,
                    "total_travel_time_hours": 0.0,
                    "total_visit_time_hours": 0.0,
                    "last_end_hour": self.start_hour,
                }
            cache_key = (
                day_number,
                tuple(self._candidate_id(row) for row in day_rows),
            )
            if cache_key in schedule_cache:
                cached = schedule_cache[cache_key]
                if cached is None:
                    raise ValueError("Cached day allocation is infeasible.")
                return cached
            try:
                built = self.build_day(
                    candidates=day_rows,
                    day_number=day_number,
                    start_location=start_location,
                    used_ids=set(),
                )
            except ValueError:
                schedule_cache[cache_key] = None
                raise
            end_text = built["items"][-1]["end_time"]
            end_hour, minute = end_text.split()[0].split(":")
            end_hour = int(end_hour) % 12
            if end_text.endswith("PM"):
                end_hour += 12
            built["last_end_hour"] = end_hour + int(minute) / 60
            schedule_cache[cache_key] = built
            return built

        def state_cost(days):
            metrics = [evaluate(day, index + 1) for index, day in enumerate(days)]
            loads = [
                m["total_visit_time_hours"] + m["total_travel_time_hours"]
                for m in metrics
            ]
            mean_load = sum(loads) / max(1, len(loads))
            balance_penalty = sum((load - mean_load) ** 2 for load in loads)
            route_cost = sum(
                m["total_distance_km"] + 10.0 * m["total_travel_time_hours"]
                for m in metrics
            )
            # Recommendation scores break otherwise similar placement/order ties.
            relevance_penalty = sum(
                position * self.get_recommendation_score(row)
                for day in days
                for position, row in enumerate(day)
            )
            # When loads/routes tie, prefer to use earlier trip days first.
            # Without this occupancy tie-break, empty day tuples sorted before
            # populated ones and the beam could push every visit to the end
            # of a multi-day itinerary.
            occupancy_key = tuple(0 if day else 1 for day in days)
            attraction_key = tuple(
                tuple(self._candidate_id(row) for row in day)
                for day in days
            )
            tie_key = (occupancy_key, attraction_key)
            return route_cost + 0.25 * balance_penalty + 0.001 * relevance_penalty, tie_key

        beam = [(empty,)]
        for candidate_index, candidate in enumerate(rows):
            next_states = {}
            remaining_after = len(rows) - candidate_index - 1
            for (days,) in beam:
                free_slots = sum(
                    max(0, self.max_attractions_per_day - len(day))
                    for day in days
                )
                if free_slots < remaining_after + 1:
                    continue
                for day_index, day in enumerate(days):
                    if len(day) >= self.max_attractions_per_day:
                        continue
                    for insert_at in range(len(day) + 1):
                        proposed = [list(items) for items in days]
                        proposed[day_index].insert(insert_at, candidate)
                        try:
                            evaluate(proposed[day_index], day_index + 1)
                        except ValueError:
                            continue
                        state_key = tuple(
                            tuple(self._candidate_id(row) for row in items)
                            for items in proposed
                        )
                        if state_key not in next_states:
                            cost, tie_key = state_cost(proposed)
                            next_states[state_key] = (cost, tie_key, proposed)

            if not next_states:
                raise ValueError(
                    f"Scheduling infeasible for {number_of_days} requested days, "
                    f"{len(rows)} candidates, and a daily limit of "
                    f"{self.max_attractions_per_day}; no feasible allocation "
                    f"was found while placing attraction {self._candidate_id(candidate)!r}."
                )

            best = heapq.nsmallest(
                beam_width,
                next_states.values(),
                key=lambda state: (state[0], state[1]),
            )
            beam = [(state[2],) for state in best]

        return beam[0][0]

    # ========================================================================
    # BUILD ONE DAY
    # ========================================================================

    def build_day(
        self,
        candidates,
        day_number: int,
        start_location: Dict,
        used_ids: Set[str],
        preserve_all: bool = True,
    ) -> Dict:
        """
        Build one day.

        Activities that cannot fit within the daily window cause an
        explicit error. The downstream GA rebuilds timestamps after
        optimization, but must never receive an overrun as success.
        """

        itinerary_items = []

        current_time = (
            self.start_hour
        )

        current_location = {
            "latitude":
                start_location.get(
                    "latitude"
                ),

            "longitude":
                start_location.get(
                    "longitude"
                ),
        }

        total_distance = 0.0
        total_travel_time = 0.0
        total_visit_time = 0.0

        interests = set()

        for attraction in candidates:

            attraction_id = safe_text(
                attraction.get(
                    "attraction_id"
                )
            )

            if not attraction_id:

                attraction_id = safe_text(
                    attraction.get(
                        "id"
                    )
                )

            if not attraction_id:

                attraction_id = safe_text(
                    attraction.get(
                        "attraction_name"
                    )
                )

            if (
                attraction_id
                in used_ids
            ):
                continue

            # ------------------------------------------------
            # Distance
            # ------------------------------------------------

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

            visit_duration = (
                self.get_visit_duration(
                    attraction
                )
            )

            # ------------------------------------------------
            # Lunch.
            # ------------------------------------------------

            if (
                current_time
                >= self.lunch_start
                and
                current_time
                < self.lunch_end
            ):

                current_time = (
                    self.lunch_end
                )

            arrival_time = (
                current_time
                + travel_time
            )

            # ------------------------------------------------
            # If activity crosses lunch,
            # move it after lunch.
            # ------------------------------------------------

            if (
                arrival_time
                < self.lunch_start
                and
                arrival_time
                + visit_duration
                > self.lunch_start
            ):

                arrival_time = (
                    self.lunch_end
                )

            visit_start = (
                arrival_time
            )

            visit_end = (
                visit_start
                + visit_duration
            )

            if visit_end > self.end_hour:
                raise ValueError(
                    f"Cannot schedule {len(candidates)} attractions on day "
                    f"{day_number} within {self.start_hour:g}:00–"
                    f"{self.end_hour:g}:00 while respecting lunch and "
                    "travel time. No candidates were dropped."
                )

            matched_interests = (
                self.get_matched_interests(
                    attraction
                )
            )

            raw_lat = safe_float(attraction.get("latitude"), None)
            raw_lon = safe_float(attraction.get("longitude"), None)
            item_lat = (
                raw_lat
                if raw_lat is not None and math.isfinite(raw_lat)
                else safe_float(start_location.get("latitude"), None)
            )
            item_lon = (
                raw_lon
                if raw_lon is not None and math.isfinite(raw_lon)
                else safe_float(start_location.get("longitude"), None)
            )

            item = {

                "order":
                    len(
                        itinerary_items
                    ) + 1,

                "attraction_id":
                    attraction_id,

                "attraction_name":
                    safe_text(
                        attraction.get(
                            "attraction_name"
                        )
                    ),

                "name":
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

                "description":
                    safe_text(
                        attraction.get(
                            "description"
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

                "final_score":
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
                    visit_duration,

                "start_time":
                    format_time(
                        visit_start
                    ),

                "end_time":
                    format_time(
                        visit_end
                    ),

                "latitude":
                    item_lat,

                "longitude":
                    item_lon,
            }

            itinerary_items.append(
                item
            )

            used_ids.add(
                attraction_id
            )

            interests.update(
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

            current_time = (
                visit_end
            )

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

            "start_location": {
                "latitude":
                    start_location.get(
                        "latitude"
                    ),

                "longitude":
                    start_location.get(
                        "longitude"
                    ),
            },

            "items":
                itinerary_items,

            "activities":
                itinerary_items,

            "total_attractions":
                len(
                    itinerary_items
                ),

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
                    interests
                ),
        }

    # ========================================================================
    # MAIN SCHEDULE
    # ========================================================================

    def schedule(
        self,
        ranked_attractions,
        number_of_days: int,
        start_latitude: Optional[
            float
        ] = None,
        start_longitude: Optional[
            float
        ] = None,
    ) -> Dict:
        """
        Generate initial itinerary.

        ALL ranked attractions are preserved.
        """

        candidates = (
            self._normalize_candidates(
                ranked_attractions
            )
        )

        requested_days = int(number_of_days)
        if requested_days <= 0:
            raise ValueError("number_of_days must be greater than zero.")

        if candidates.empty:

            return {
                "success": False,

                "message":
                    "No ranked attractions available.",

                "days": [],
            }

        # ----------------------------------------------------
        # Starting location.
        # ----------------------------------------------------

        if (
            start_latitude is not None
            and
            start_longitude is not None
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

            first = (
                candidates.iloc[0]
            )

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

        # Reject count overflow up front, then allocate using duration,
        # route distance, travel time, recommendation score, and feasibility.
        self._distribute_attractions(candidates, requested_days)
        candidate_days = self._allocate_feasible_candidates(
            candidates,
            requested_days,
            starting_location,
        )

        # ----------------------------------------------------
        # Build days.
        # ----------------------------------------------------

        used_ids = set()

        days = []

        for day_number, day_candidates in enumerate(
            candidate_days,
            start=1,
        ):

            try:
                day = self.build_day(
                    candidates=day_candidates,
                    day_number=day_number,
                    start_location=starting_location,
                    used_ids=used_ids,
                    preserve_all=True,
                )
            except ValueError as exc:
                raise ValueError(str(exc)) from exc

            days.append(
                day
            )

        # ----------------------------------------------------
        # INTEGRITY CHECK
        # ----------------------------------------------------

        total_candidates = len(
            candidates
        )

        total_scheduled = sum(
            day.get(
                "total_attractions",
                0,
            )
            for day in days
        )

        if (
            total_scheduled
            != total_candidates
        ):

            raise RuntimeError(
                "GreedyScheduler lost "
                "attractions: "
                f"expected "
                f"{total_candidates}, "
                f"got "
                f"{total_scheduled}."
            )

        # ----------------------------------------------------
        # Totals.
        # ----------------------------------------------------

        total_distance = sum(
            day.get(
                "total_distance_km",
                0.0,
            )
            for day in days
        )

        total_travel_time = sum(
            day.get(
                "total_travel_time_hours",
                0.0,
            )
            for day in days
        )

        total_visit_time = sum(
            day.get(
                "total_visit_time_hours",
                0.0,
            )
            for day in days
        )

        # ----------------------------------------------------
        # Result.
        # ----------------------------------------------------

        return {

            "success":
                True,

            "number_of_days":
                len(days),

            "days":
                days,

            "day_sizes":
                [
                    len(
                        day.get(
                            "items",
                            []
                        )
                    )
                    for day in days
                ],

            "total_attractions":
                total_scheduled,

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
                    total_candidates
                    - total_scheduled,
                    0,
                ),
        }


# ============================================================================
# MANUAL TEST
# ============================================================================

if __name__ == "__main__":

    print()
    print(
        "=" * 80
    )

    print(
        "SMARTTRIP AI - GREEDY SCHEDULER"
    )

    print(
        "=" * 80
    )

    print(
        "Module loaded successfully."
    )

    print(
        "Run tests.test_full_itinerary "
        "to test the complete pipeline."
    )

    print(
        "=" * 80
    )
