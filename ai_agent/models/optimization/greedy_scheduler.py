# Initial Day-by-Day Greedy Scheduler for Smart Trip AI.
# This module takes ranked attractions and builds a valid starting multi-day itinerary before Genetic Algorithm refinement.
# It assigns exact arrival and departure times between 9:00 AM and 6:00 PM while respecting travel time and a 1:00 PM to 2:00 PM lunch break.
# A beam-search allocator ensures every chosen attraction fits into a feasible daily slot without exceeding daily limits.

import os
import sys
import math
import heapq

from typing import Optional, Dict, List, Set, Any

import pandas as pd


# Locate the root ai_agent directory and add it to sys.path so shared project modules resolve cleanly.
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


# Default daily schedule window (9:00 AM to 6:00 PM), lunch break window, travel speed, and visit duration bounds.
DEFAULT_START_HOUR = 9.0
DEFAULT_END_HOUR = 18.0

DEFAULT_LUNCH_START = 13.0
DEFAULT_LUNCH_END = 14.0

DEFAULT_TRAVEL_SPEED_KMH = 25.0
DEFAULT_MIN_TRAVEL_TIME_HOURS = 0.10

DEFAULT_MIN_VISIT_DURATION_HOURS = 0.5
DEFAULT_MAX_VISIT_DURATION_HOURS = 4.0

DEFAULT_MAX_ATTRACTIONS_PER_DAY = 6


# Safely converts any numeric or comma-formatted string value into a float.
# Takes value and a fallback default float, and returns the converted float (or default on failure).
def safe_float(
    value: Any,
    default: float = 0.0,
):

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


# Safely converts any value into a trimmed string while treating None and pandas NaN values as empty strings.
# Takes value of any type and returns a clean string.
def safe_text(
    value: Any,
) -> str:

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


# Converts a decimal hour (such as 13.5) into a 12-hour clock string (such as "1:30 PM").
# Takes decimal_hour as a float and returns a formatted AM/PM time string.
def format_time(
    decimal_hour: float,
) -> str:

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

    # Carry over 60 rounded minutes into the next hour cleanly.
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


# Computes the straight-line great-circle distance in kilometers between two GPS coordinates using the Haversine formula.
# Takes two latitude/longitude pairs and returns the distance in kilometers (or 0.0 if coordinates are invalid).
def haversine_distance_km(
    lat1,
    lon1,
    lat2,
    lon2,
) -> float:

    try:

        # Convert latitude and longitude degrees into radians for trigonometric math.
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

    # Apply the Haversine formula on Earth's mean radius (6,371 km).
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


# Builds an initial feasible day-by-day travel schedule from ranked attractions using time windows and travel distances.
class GreedyScheduler:

    # Configures the scheduler with daily operating hours, lunch break hours, travel speed, and maximum stops per day.
    # Validates max_attractions_per_day and stores all scheduling rules on the instance.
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


    # Reads how many hours a traveler needs at an attraction, converting minutes to hours and clamping to [0.5, 4.0] hours.
    # Takes an attraction row or dictionary and returns the bounded visit duration in hours.
    def get_visit_duration(
        self,
        attraction,
    ) -> float:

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

            # Parse text durations such as "90 minutes" or "2 hours" into decimal hours.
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


    # Extracts the numerical ranking score assigned to an attraction by the RecommendationRanker.
    # Takes an attraction row or dictionary and returns its score as a float (or 0.0 if missing).
    def get_recommendation_score(
        self,
        attraction,
    ) -> float:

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


    # Extracts the list of user interest tags matched by an attraction (handling lists, sets, tuples, or stringified lists).
    # Takes an attraction object and returns a clean list of interest strings.
    def get_matched_interests(
        self,
        attraction,
    ) -> List[str]:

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


    # Calculates the travel distance in kilometers from the traveler's current GPS position to the next attraction.
    # Takes current_location dict and attraction record, and returns Haversine distance in km (or 0.0 if coordinates are missing).
    def calculate_distance(
        self,
        current_location: Dict,
        attraction,
    ) -> float:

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


    # Estimates travel time in hours from distance divided by average road speed, enforcing a 6-minute (0.10 hr) minimum buffer.
    # Takes distance_km as a float and returns travel duration in hours.
    def calculate_travel_time(
        self,
        distance_km: float,
    ) -> float:

        if distance_km <= 0:

            return (
                DEFAULT_MIN_TRAVEL_TIME_HOURS
            )

        return max(
            distance_km
            / self.travel_speed_kmh,
            DEFAULT_MIN_TRAVEL_TIME_HOURS,
        )


    # Converts input attractions into a deduplicated pandas DataFrame sorted from highest to lowest final_score.
    # Takes ranked_attractions (list or DataFrame) and returns a normalized, sorted DataFrame.
    def _normalize_candidates(
        self,
        ranked_attractions,
    ) -> pd.DataFrame:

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


        # Remove duplicate attraction IDs and ensure a standardized final_score column exists for sorting.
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


    # Checks total daily capacity and calculates an even target count of attractions per day across the trip.
    # Takes candidates DataFrame and number_of_days, raises ValueError if over capacity, and returns non-zero daily target counts.
    def _distribute_attractions(
    self,
    candidates: pd.DataFrame,
    number_of_days: int,
    ) -> List[int]:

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

        # Divide attractions evenly across days and distribute any remainder one-by-one to the earliest days.
        base, remainder = divmod(total, requested_days)

        sizes = [
            base + (1 if day_index < remainder else 0)
            for day_index in range(requested_days)
        ]

        return [size for size in sizes if size > 0]

    # Deals candidate rows round-robin across days while respecting each day's target size.
    # Takes candidates DataFrame and day_sizes list, and returns a list of attraction row lists per day.
    def _create_day_candidates(
        self,
        candidates: pd.DataFrame,
        day_sizes: List[int],
    ) -> List[
        List[pd.Series]
    ]:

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

    # Returns a stable string identifier for an attraction row using attraction_id, id, or attraction_name.
    # Takes an attraction record and returns its unique identifier string.
    def _candidate_id(self, attraction) -> str:
        return (
            safe_text(attraction.get("attraction_id"))
            or safe_text(attraction.get("id"))
            or safe_text(attraction.get("attraction_name"))
        )

    # Uses beam search to place all candidate attractions into feasible daily sequences that obey time windows and minimize route cost.
    # Takes candidates DataFrame, number_of_days, start_location, and beam_width; returns the best list of daily candidate lists.
    def _allocate_feasible_candidates(
        self,
        candidates: pd.DataFrame,
        number_of_days: int,
        start_location: Dict[str, Any],
        beam_width: int = 64,
    ) -> List[List[Any]]:
        # Place longer-duration and higher-scoring attractions first so the hardest items are scheduled early.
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

        # Helper that tests whether a single day's ordered list fits inside daily hours and caches the result.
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

        # Helper that scores a multi-day partial plan by combining travel distance, workload balance across days, and score order.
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
            relevance_penalty = sum(
                position * self.get_recommendation_score(row)
                for day in days
                for position, row in enumerate(day)
            )
            occupancy_key = tuple(0 if day else 1 for day in days)
            attraction_key = tuple(
                tuple(self._candidate_id(row) for row in day)
                for day in days
            )
            tie_key = (occupancy_key, attraction_key)
            return route_cost + 0.25 * balance_penalty + 0.001 * relevance_penalty, tie_key

        # Expand the beam one attraction at a time, trying every valid day and insertion position and keeping the lowest-cost beam_width states.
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


    # Builds a timed single-day itinerary from an ordered list of attractions while checking travel times, lunch break, and closing hour.
    # Takes day candidates, day_number, start_location, and used_ids set; returns a structured day dictionary (or raises ValueError if infeasible).
    def build_day(
        self,
        candidates,
        day_number: int,
        start_location: Dict,
        used_ids: Set[str],
        preserve_all: bool = True,
    ) -> Dict:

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

        # Walk through each candidate attraction in sequence and compute its travel leg, lunch adjustment, and visit window.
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

            # Skip any attraction that has already been scheduled earlier in the trip.
            if (
                attraction_id
                in used_ids
            ):
                continue


            # Compute road distance, travel time, and expected visit duration for this stop.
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


            # Lunch-window check: if departure or visit overlaps 1:00 PM - 2:00 PM, shift start time to after lunch (2:00 PM).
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

            # Daily end-of-day window check: raise ValueError if the visit finishes past the 6:00 PM daily cutoff.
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

            # Package the scheduled stop with formatted AM/PM times, scores, coordinates, and travel metrics.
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

            # Advance the clock and current GPS position to the end of this visit and accumulate daily totals.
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


    # Main entry point that schedules ranked attractions across all requested trip days into a complete initial itinerary.
    # Takes ranked_attractions, number_of_days, and optional starting GPS coordinates; returns the multi-day itinerary dictionary.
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

        # Clean, deduplicate, and sort the input attractions by score, then validate the requested day count.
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


        # Set the daily starting coordinates from user input or fall back to the top-ranked attraction's location.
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

        # Verify total capacity and run the beam-search allocator to find a feasible day-by-day grouping.
        self._distribute_attractions(candidates, requested_days)
        candidate_days = self._allocate_feasible_candidates(
            candidates,
            requested_days,
            starting_location,
        )


        # Build each day's exact timed schedule and confirm zero candidate attractions were dropped.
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


        # Aggregate trip-wide distance, travel hours, and visit hours across all scheduled days.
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


# Quick smoke-check banner printed when greedy_scheduler.py is executed directly from the command line.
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
