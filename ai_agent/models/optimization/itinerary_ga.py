"""
SmartTrip AI - Itinerary Genetic Algorithm

Optimizes attraction ordering while preserving every attraction
selected by the recommendation / scheduling pipeline.

IMPORTANT:
The GA changes attraction order.

Therefore timestamps from the original itinerary MUST NOT be
reused after GA optimization.

This module:

1. Preserves the original day sizes.
2. Optimizes attraction ordering.
3. Rebuilds timestamps after optimization.
4. Prevents overlapping activities.
5. Tries different permutations when a day's order does not fit.
6. Never silently drops an attraction.
"""

import copy
import math
import os
import random
import sys
from datetime import datetime

from itertools import permutations
from typing import Any, Dict, List, Optional, Tuple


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

DEFAULT_POPULATION_SIZE = 40
DEFAULT_GENERATIONS = 80
DEFAULT_MUTATION_RATE = 0.15
DEFAULT_CROSSOVER_RATE = 0.85
DEFAULT_ELITE_SIZE = 4

DEFAULT_START_HOUR = 9.0
DEFAULT_END_HOUR = 18.0

DEFAULT_LUNCH_START = 13.0
DEFAULT_LUNCH_END = 14.0

DEFAULT_MAX_DAILY_VISIT_HOURS = 8.0
DEFAULT_MAX_DAILY_TRAVEL_HOURS = 2.0
DEFAULT_MAX_DAILY_ATTRACTIONS = 6

DEFAULT_TRAVEL_SPEED_KMH = 25.0
DEFAULT_MIN_TRAVEL_TIME_HOURS = 0.10

DEFAULT_MIN_VISIT_DURATION_HOURS = 0.5
DEFAULT_MAX_VISIT_DURATION_HOURS = 4.0


# ============================================================================
# HELPERS
# ============================================================================

def safe_float(
    value: Any,
    default: float = 0.0,
) -> float:

    if value is None:
        return default

    try:

        if isinstance(value, str):
            value = value.replace(",", "").strip()

        return float(value)

    except (
        ValueError,
        TypeError,
    ):
        return default


def safe_text(
    value: Any,
) -> str:

    if value is None:
        return ""

    return str(value).strip()


def format_time(
    decimal_hour: float,
) -> str:

    decimal_hour = max(
        0.0,
        float(decimal_hour),
    )

    hour = int(decimal_hour)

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
    latitude_1: float,
    longitude_1: float,
    latitude_2: float,
    longitude_2: float,
) -> float:

    try:

        latitude_1 = float(
            latitude_1
        )

        longitude_1 = float(
            longitude_1
        )

        latitude_2 = float(
            latitude_2
        )

        longitude_2 = float(
            longitude_2
        )

    except (
        TypeError,
        ValueError,
    ):

        return 0.0

    lat1 = math.radians(
        latitude_1
    )

    lon1 = math.radians(
        longitude_1
    )

    lat2 = math.radians(
        latitude_2
    )

    lon2 = math.radians(
        longitude_2
    )

    d_lat = lat2 - lat1
    d_lon = lon2 - lon1

    a = (
        math.sin(
            d_lat / 2
        ) ** 2
        +
        math.cos(lat1)
        *
        math.cos(lat2)
        *
        math.sin(
            d_lon / 2
        ) ** 2
    )

    a = max(
        0.0,
        min(
            1.0,
            a,
        ),
    )

    return (
        6371.0
        *
        2.0
        *
        math.asin(
            math.sqrt(a)
        )
    )


# ============================================================================
# ITINERARY GA
# ============================================================================

class ItineraryGA:

    def __init__(
        self,
        population_size: int = DEFAULT_POPULATION_SIZE,
        generations: int = DEFAULT_GENERATIONS,
        mutation_rate: float = DEFAULT_MUTATION_RATE,
        crossover_rate: float = DEFAULT_CROSSOVER_RATE,
        elite_size: int = DEFAULT_ELITE_SIZE,
        random_seed: int = 42,
    ):

        self.population_size = max(
            4,
            int(population_size),
        )

        self.generations = max(
            1,
            int(generations),
        )

        self.mutation_rate = max(
            0.0,
            min(
                1.0,
                float(mutation_rate),
            ),
        )

        self.crossover_rate = max(
            0.0,
            min(
                1.0,
                float(crossover_rate),
            ),
        )

        self.elite_size = max(
            1,
            min(
                int(elite_size),
                self.population_size - 1,
            ),
        )

        self.random = random.Random(
            random_seed
        )

    # ========================================================================
    # DATA ACCESS
    # ========================================================================

    def _get_days(
        self,
        itinerary: Any,
    ) -> List[Dict[str, Any]]:

        if itinerary is None:
            return []

        if isinstance(
            itinerary,
            dict,
        ):

            days = itinerary.get(
                "days"
            )

            if isinstance(
                days,
                list,
            ):
                return days

            days = itinerary.get(
                "itinerary"
            )

            if isinstance(
                days,
                list,
            ):
                return days

        if isinstance(
            itinerary,
            list,
        ):
            return itinerary

        return []

    def _get_day_items(
        self,
        day: Dict[str, Any],
    ) -> List[Dict[str, Any]]:

        if not isinstance(
            day,
            dict,
        ):
            return []

        for key in (
            "items",
            "activities",
            "attractions",
            "schedule",
            "places",
            "visits",
        ):

            value = day.get(
                key
            )

            if isinstance(
                value,
                list,
            ):
                return value

        return []

    def _get_id(
        self,
        item: Dict[str, Any],
    ) -> str:

        for key in (
            "attraction_id",
            "id",
            "place_id",
        ):

            value = item.get(
                key
            )

            if value is not None:
                return str(value)

        return self._get_name(
            item
        )

    def _get_name(
        self,
        item: Dict[str, Any],
    ) -> str:

        for key in (
            "attraction_name",
            "name",
            "title",
            "place_name",
        ):

            value = item.get(
                key
            )

            if value is not None:
                return str(value)

        return "Unknown Attraction"

    def _get_score(
        self,
        item: Dict[str, Any],
    ) -> float:

        for key in (
            "final_score",
            "recommendation_score",
            "score",
            "rank_score",
        ):

            if key in item:

                return safe_float(
                    item.get(key),
                    0.0,
                )

        return 0.0

    def _get_visit_duration(
        self,
        item: Dict[str, Any],
    ) -> float:

        keys = [
            "visit_duration_hours",
            "estimated_visit_duration_hours",
            "estimated_visit_duration",
            "duration_hours",
        ]

        for key in keys:

            if key not in item:
                continue

            value = item.get(
                key
            )

            if value is None:
                continue

            if isinstance(
                value,
                str,
            ):

                text = value.lower().strip()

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

    def _get_interests(
        self,
        item: Dict[str, Any],
    ) -> List[str]:

        value = item.get(
            "matched_interests",
            [],
        )

        if isinstance(
            value,
            (
                list,
                tuple,
                set,
            ),
        ):

            return [
                str(x).strip().lower()
                for x in value
                if str(x).strip()
            ]

        if isinstance(
            value,
            str,
        ):

            value = value.strip()

            if not value:
                return []

            value = value.strip(
                "[]"
            )

            return [
                x.strip()
                .strip("'\"")
                .lower()
                for x in value.split(",")
                if x.strip()
            ]

        return []

    def _get_coordinates(
        self,
        item: Dict[str, Any],
    ) -> Tuple[
        Optional[float],
        Optional[float],
    ]:

        latitude = None
        longitude = None

        for key in (
            "latitude",
            "lat",
        ):

            if key in item:

                try:

                    latitude = float(
                        item[key]
                    )

                    break

                except (
                    TypeError,
                    ValueError,
                ):
                    pass

        for key in (
            "longitude",
            "lon",
            "lng",
        ):

            if key in item:

                try:

                    longitude = float(
                        item[key]
                    )

                    break

                except (
                    TypeError,
                    ValueError,
                ):
                    pass

        return (
            latitude,
            longitude,
        )

    # ========================================================================
    # ROUTING
    # ========================================================================

    def _travel_distance(
        self,
        first: Dict[str, Any],
        second: Dict[str, Any],
    ) -> float:

        lat1, lon1 = (
            self._get_coordinates(
                first
            )
        )

        lat2, lon2 = (
            self._get_coordinates(
                second
            )
        )

        if any(
            value is None
            for value in (
                lat1,
                lon1,
                lat2,
                lon2,
            )
        ):
            return 0.0

        return haversine_distance_km(
            lat1,
            lon1,
            lat2,
            lon2,
        )

    def _travel_time(
        self,
        first: Dict[str, Any],
        second: Dict[str, Any],
    ) -> float:

        distance = (
            self._travel_distance(
                first,
                second,
            )
        )

        if distance <= 0:
            return DEFAULT_MIN_TRAVEL_TIME_HOURS

        return max(
            distance
            / DEFAULT_TRAVEL_SPEED_KMH,
            DEFAULT_MIN_TRAVEL_TIME_HOURS,
        )

    # ========================================================================
    # DAILY METRICS
    # ========================================================================

    def _daily_visit_hours(
        self,
        day: List[Dict[str, Any]],
    ) -> float:

        return sum(
            self._get_visit_duration(
                item
            )
            for item in day
        )

    def _daily_travel_hours(
        self,
        day: List[Dict[str, Any]],
    ) -> float:

        if len(day) <= 1:
            return 0.0

        return sum(
            self._travel_time(
                day[index],
                day[index + 1],
            )
            for index in range(
                len(day) - 1
            )
        )

    def _daily_distance(
        self,
        day: List[Dict[str, Any]],
    ) -> float:

        if len(day) <= 1:
            return 0.0

        return sum(
            self._travel_distance(
                day[index],
                day[index + 1],
            )
            for index in range(
                len(day) - 1
            )
        )

    # ========================================================================
    # FLATTEN / REBUILD
    # ========================================================================

    def _flatten_itinerary(
        self,
        itinerary: Any,
    ) -> Tuple[
        List[Dict[str, Any]],
        List[int],
    ]:

        days = self._get_days(
            itinerary
        )

        attractions = []

        day_sizes = []

        for day in days:

            items = self._get_day_items(
                day
            )

            clean_items = [
                copy.deepcopy(item)
                for item in items
                if isinstance(
                    item,
                    dict,
                )
            ]

            attractions.extend(
                clean_items
            )

            day_sizes.append(
                len(clean_items)
            )

        return (
            attractions,
            day_sizes,
        )

    def _build_days_from_chromosome(
        self,
        chromosome: List[Dict[str, Any]],
        day_sizes: List[int],
    ) -> List[List[Dict[str, Any]]]:

        days = []

        cursor = 0

        for size in day_sizes:

            day = []

            for _ in range(size):

                if cursor >= len(
                    chromosome
                ):
                    break

                day.append(
                    copy.deepcopy(
                        chromosome[cursor]
                    )
                )

                cursor += 1

            days.append(
                day
            )

        return days

    # ========================================================================
    # GA POPULATION
    # ========================================================================

    def _create_initial_population(
        self,
        attractions: List[Dict[str, Any]],
    ) -> List[
        List[Dict[str, Any]]
    ]:

        population = []

        base = copy.deepcopy(
            attractions
        )

        population.append(
            copy.deepcopy(
                base
            )
        )

        while len(
            population
        ) < self.population_size:

            chromosome = copy.deepcopy(
                base
            )

            self.random.shuffle(
                chromosome
            )

            population.append(
                chromosome
            )

        return population

    # ========================================================================
    # SELECTION
    # ========================================================================

    def _tournament_selection(
        self,
        population,
        fitnesses,
        tournament_size=3,
    ):

        count = min(
            tournament_size,
            len(population),
        )

        indices = self.random.sample(
            range(
                len(population)
            ),
            count,
        )

        best = max(
            indices,
            key=lambda i:
                fitnesses[i],
        )

        return copy.deepcopy(
            population[best]
        )

    # ========================================================================
    # CROSSOVER
    # ========================================================================

    def _crossover(
        self,
        parent_a,
        parent_b,
    ):

        if len(parent_a) < 2:
            return copy.deepcopy(
                parent_a
            )

        if (
            self.random.random()
            > self.crossover_rate
        ):
            return copy.deepcopy(
                parent_a
            )

        size = len(
            parent_a
        )

        start, end = sorted(
            self.random.sample(
                range(size),
                2,
            )
        )

        child = [
            None
            for _ in range(size)
        ]

        child[start:end] = (
            copy.deepcopy(
                parent_a[start:end]
            )
        )

        used = {
            self._get_id(item)
            for item in child
            if item is not None
        }

        cursor = 0

        for item in parent_b:

            item_id = (
                self._get_id(
                    item
                )
            )

            if item_id in used:
                continue

            while (
                cursor < size
                and child[cursor]
                is not None
            ):
                cursor += 1

            if cursor >= size:
                break

            child[cursor] = (
                copy.deepcopy(
                    item
                )
            )

            used.add(
                item_id
            )

        return child

    # ========================================================================
    # MUTATION
    # ========================================================================

    def _mutate(
        self,
        chromosome,
    ):

        chromosome = copy.deepcopy(
            chromosome
        )

        if len(chromosome) < 2:
            return chromosome

        if (
            self.random.random()
            > self.mutation_rate
        ):
            return chromosome

        a, b = self.random.sample(
            range(
                len(chromosome)
            ),
            2,
        )

        chromosome[a], chromosome[b] = (
            chromosome[b],
            chromosome[a],
        )

        return chromosome

    # ========================================================================
    # FITNESS
    # ========================================================================

    def _fitness(
        self,
        chromosome,
        day_sizes,
        requested_interests=None,
    ) -> float:

        if not chromosome:
            return 0.0

        days = (
            self._build_days_from_chromosome(
                chromosome,
                day_sizes,
            )
        )

        requested = {
            str(x).strip().lower()
            for x in (
                requested_interests or []
            )
            if str(x).strip()
        }

        total_score = 0.0

        # ----------------------------------------------------
        # Recommendation quality
        # ----------------------------------------------------

        scores = [
            self._get_score(item)
            for item in chromosome
        ]

        if scores:

            total_score += (
                sum(scores)
                / len(scores)
            ) * 40.0

        # ----------------------------------------------------
        # Interest coverage
        # ----------------------------------------------------

        if requested:

            matched = set()

            for item in chromosome:

                matched.update(
                    self._get_interests(
                        item
                    )
                )

            coverage = (
                len(
                    matched.intersection(
                        requested
                    )
                )
                / len(requested)
            )

            total_score += (
                coverage * 30.0
            )

        # ----------------------------------------------------
        # Daily feasibility
        # ----------------------------------------------------

        total_distance = 0.0
        total_travel = 0.0

        for day in days:

            visit_hours = (
                self._daily_visit_hours(
                    day
                )
            )

            travel_hours = (
                self._daily_travel_hours(
                    day
                )
            )

            distance = (
                self._daily_distance(
                    day
                )
            )

            total_distance += distance
            total_travel += travel_hours

            if (
                visit_hours
                > DEFAULT_MAX_DAILY_VISIT_HOURS
            ):

                total_score -= (
                    visit_hours
                    - DEFAULT_MAX_DAILY_VISIT_HOURS
                ) * 15.0

            if (
                travel_hours
                > DEFAULT_MAX_DAILY_TRAVEL_HOURS
            ):

                total_score -= (
                    travel_hours
                    - DEFAULT_MAX_DAILY_TRAVEL_HOURS
                ) * 12.0

            available_hours = (
                DEFAULT_END_HOUR
                - DEFAULT_START_HOUR
            )

            required_hours = (
                visit_hours
                + travel_hours
            )

            if (
                required_hours
                > available_hours
            ):

                total_score -= (
                    required_hours
                    - available_hours
                ) * 25.0

        # ----------------------------------------------------
        # Travel penalty
        # ----------------------------------------------------

        total_score -= (
            total_distance * 0.35
        )

        total_score -= (
            total_travel * 4.0
        )

        # ----------------------------------------------------
        # Category diversity
        # ----------------------------------------------------

        categories = set()

        for item in chromosome:

            category = safe_text(
                item.get(
                    "category",
                    ""
                )
            ).lower()

            if category:
                categories.add(
                    category
                )

        total_score += (
            min(
                len(categories),
                5,
            ) * 2.0
        )

        return float(
            total_score
        )

    # ========================================================================
    # SCHEDULING
    # ========================================================================

    def _schedule_order(
        self,
        items: List[Dict[str, Any]],
        day: Dict[str, Any],
    ) -> Optional[
        Tuple[
            List[Dict[str, Any]],
            float,
            float,
            float,
        ]
    ]:
        """
        Schedule one exact ordering.

        Returns None if the complete ordering cannot fit.

        IMPORTANT:
        This function NEVER silently drops an item.
        """

        start_location = day.get(
            "start_location",
            {},
        )

        current_lat = safe_float(
            start_location.get(
                "latitude"
            ),
            None,
        )

        current_lon = safe_float(
            start_location.get(
                "longitude"
            ),
            None,
        )

        current_time = (
            DEFAULT_START_HOUR
        )

        scheduled = []

        total_distance = 0.0
        total_travel = 0.0
        total_visit = 0.0

        interests = set()

        for original_item in items:

            item = copy.deepcopy(
                original_item
            )

            item_lat, item_lon = (
                self._get_coordinates(
                    item
                )
            )

            # ------------------------------------------------
            # Distance
            # ------------------------------------------------

            if (
                current_lat is not None
                and current_lon is not None
                and item_lat is not None
                and item_lon is not None
            ):

                distance = (
                    haversine_distance_km(
                        current_lat,
                        current_lon,
                        item_lat,
                        item_lon,
                    )
                )

            else:

                distance = safe_float(
                    item.get(
                        "distance_from_previous_km"
                    ),
                    0.0,
                )

            travel_time = max(
                distance
                / DEFAULT_TRAVEL_SPEED_KMH,
                DEFAULT_MIN_TRAVEL_TIME_HOURS,
            )

            # ------------------------------------------------
            # Travel
            # ------------------------------------------------

            arrival_time = (
                current_time
                + travel_time
            )

            # ------------------------------------------------
            # Lunch
            # ------------------------------------------------

            if (
                arrival_time
                >= DEFAULT_LUNCH_START
                and
                arrival_time
                < DEFAULT_LUNCH_END
            ):

                arrival_time = (
                    DEFAULT_LUNCH_END
                )

            visit_duration = (
                self._get_visit_duration(
                    item
                )
            )

            # Activity crossing lunch.
            if (
                arrival_time
                < DEFAULT_LUNCH_START
                and
                arrival_time
                + visit_duration
                > DEFAULT_LUNCH_START
            ):

                arrival_time = (
                    DEFAULT_LUNCH_END
                )

            visit_start = (
                arrival_time
            )

            visit_end = (
                visit_start
                + visit_duration
            )

            # ------------------------------------------------
            # Day boundary
            # ------------------------------------------------

            if (
                visit_end
                > DEFAULT_END_HOUR
            ):

                return None

            # ------------------------------------------------
            # Save
            # ------------------------------------------------

            item["order"] = (
                len(scheduled)
                + 1
            )

            item[
                "distance_from_previous_km"
            ] = round(
                distance,
                2,
            )

            item[
                "travel_time_hours"
            ] = round(
                travel_time,
                2,
            )

            # Preserve exact source visit duration while rebuilding times.
            item["visit_duration_hours"] = visit_duration

            item["start_time"] = (
                format_time(
                    visit_start
                )
            )

            item["end_time"] = (
                format_time(
                    visit_end
                )
            )

            scheduled.append(
                item
            )

            total_distance += (
                distance
            )

            total_travel += (
                travel_time
            )

            total_visit += (
                visit_duration
            )

            interests.update(
                self._get_interests(
                    item
                )
            )

            current_time = (
                visit_end
            )

            current_lat = item_lat
            current_lon = item_lon

        return (
            scheduled,
            total_distance,
            total_travel,
            total_visit,
        )

    def _find_best_feasible_order(
        self,
        items: List[Dict[str, Any]],
        day: Dict[str, Any],
    ) -> Tuple[
        List[Dict[str, Any]],
        float,
        float,
        float,
    ]:
        """
        Find a feasible ordering that preserves EVERY item.

        Since SmartTrip currently limits a day to a small number
        of attractions, exhaustive permutation search is practical.

        6 attractions = 720 permutations.
        """

        if len(items) <= 1:

            result = self._schedule_order(
                items,
                day,
            )

            if result is not None:
                return result

            # Extremely defensive fallback.
            return (
                copy.deepcopy(items),
                0.0,
                0.0,
                sum(
                    self._get_visit_duration(
                        item
                    )
                    for item in items
                ),
            )

        best_result = None
        best_cost = float("inf")

        # ----------------------------------------------------
        # Try every possible order.
        # ----------------------------------------------------

        for candidate_order in permutations(
            items
        ):

            result = (
                self._schedule_order(
                    list(candidate_order),
                    day,
                )
            )

            if result is None:
                continue

            (
                scheduled,
                distance,
                travel,
                visit,
            ) = result

            # Prefer shorter routes.
            cost = (
                distance
                + travel * 10.0
            )

            # Prefer higher recommendation scores.
            score_penalty = sum(
                self._get_score(item)
                for item in scheduled
            )

            cost -= (
                score_penalty * 5.0
            )

            if cost < best_cost:

                best_cost = cost

                best_result = result

        # ----------------------------------------------------
        # If no permutation fits, preserve everything anyway.
        #
        # This is a safety fallback. It does NOT silently
        # delete activities.
        # ----------------------------------------------------

        if best_result is None:

            # Start with score-based ordering.
            fallback = sorted(
                items,
                key=lambda item:
                    self._get_score(item),
                reverse=True,
            )

            current_time = (
                DEFAULT_START_HOUR
            )

            scheduled = []

            total_distance = 0.0
            total_travel = 0.0
            total_visit = 0.0

            start_location = day.get(
                "start_location",
                {},
            )

            current_lat = safe_float(
                start_location.get(
                    "latitude"
                ),
                None,
            )

            current_lon = safe_float(
                start_location.get(
                    "longitude"
                ),
                    None,
            )

            for item in fallback:

                item = copy.deepcopy(
                    item
                )

                item_lat, item_lon = (
                    self._get_coordinates(
                        item
                    )
                )

                if (
                    current_lat is not None
                    and current_lon is not None
                    and item_lat is not None
                    and item_lon is not None
                ):

                    distance = (
                        haversine_distance_km(
                            current_lat,
                            current_lon,
                            item_lat,
                            item_lon,
                        )
                    )

                else:

                    distance = 0.0

                travel = max(
                    distance
                    / DEFAULT_TRAVEL_SPEED_KMH,
                    DEFAULT_MIN_TRAVEL_TIME_HOURS,
                )

                arrival = (
                    current_time
                    + travel
                )

                if (
                    arrival
                    >= DEFAULT_LUNCH_START
                    and
                    arrival
                    < DEFAULT_LUNCH_END
                ):

                    arrival = (
                        DEFAULT_LUNCH_END
                    )

                duration = (
                    self._get_visit_duration(
                        item
                    )
                )

                if (
                    arrival
                    < DEFAULT_LUNCH_START
                    and
                    arrival + duration
                    > DEFAULT_LUNCH_START
                ):

                    arrival = (
                        DEFAULT_LUNCH_END
                    )

                end = (
                    arrival
                    + duration
                )

                # Do NOT discard.
                # If the day is genuinely impossible,
                # continue sequentially. This preserves
                # every attraction.
                item["order"] = (
                    len(scheduled)
                    + 1
                )

                item[
                    "distance_from_previous_km"
                ] = round(
                    distance,
                    2,
                )

                item[
                    "travel_time_hours"
                ] = round(
                    travel,
                    2,
                )

                # Keep the source duration exact; rounding here can silently
                # change the duration supplied by the recommendation catalog.
                item["visit_duration_hours"] = duration

                item["start_time"] = (
                    format_time(
                        arrival
                    )
                )

                item["end_time"] = (
                    format_time(
                        end
                    )
                )

                scheduled.append(
                    item
                )

                total_distance += (
                    distance
                )

                total_travel += (
                    travel
                )

                total_visit += (
                    duration
                )

                current_time = end

                current_lat = item_lat
                current_lon = item_lon

            return (
                scheduled,
                total_distance,
                total_travel,
                total_visit,
            )

        return best_result

    # ========================================================================
    # FINAL DAY REBUILD
    # ========================================================================

    def _reschedule_day(
        self,
        items: List[Dict[str, Any]],
        day: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Rebuild one day.

        Unlike the previous version, this method NEVER removes
        an attraction just because the original GA ordering did
        not fit.
        """

        (
            scheduled,
            total_distance,
            total_travel,
            total_visit,
        ) = self._find_best_feasible_order(
            items,
            day,
        )

        covered = set()

        for item in scheduled:

            covered.update(
                self._get_interests(
                    item
                )
            )

        return {
            **day,

            "items": scheduled,

            "total_attractions": len(
                scheduled
            ),

            "total_distance_km": round(
                total_distance,
                2,
            ),

            "total_travel_time_hours": round(
                total_travel,
                2,
            ),

            "total_visit_time_hours": round(
                total_visit,
                2,
            ),

            "interests_covered": sorted(
                covered
            ),
        }

    def _reschedule_optimized_itinerary(
        self,
        optimized_itinerary: Dict[str, Any],
        optimized_days: List[
            List[Dict[str, Any]]
        ],
    ) -> Dict[str, Any]:

        output_days = (
            self._get_days(
                optimized_itinerary
            )
        )

        rebuilt_days = []

        for index, items in enumerate(
            optimized_days
        ):

            if index >= len(
                output_days
            ):
                break

            day = output_days[
                index
            ]

            rebuilt_day = (
                self._reschedule_day(
                    items,
                    day,
                )
            )

            rebuilt_days.append(
                rebuilt_day
            )

        optimized_itinerary[
            "days"
        ] = rebuilt_days

        # ----------------------------------------------------
        # Overall totals
        # ----------------------------------------------------

        optimized_itinerary[
            "total_attractions"
        ] = sum(
            day.get(
                "total_attractions",
                0,
            )
            for day in rebuilt_days
        )

        optimized_itinerary[
            "total_distance_km"
        ] = round(
            sum(
                day.get(
                    "total_distance_km",
                    0.0,
                )
                for day in rebuilt_days
            ),
            2,
        )

        optimized_itinerary[
            "total_travel_time_hours"
        ] = round(
            sum(
                day.get(
                    "total_travel_time_hours",
                    0.0,
                )
                for day in rebuilt_days
            ),
            2,
        )

        optimized_itinerary[
            "total_visit_time_hours"
        ] = round(
            sum(
                day.get(
                    "total_visit_time_hours",
                    0.0,
                )
                for day in rebuilt_days
            ),
            2,
        )

        return optimized_itinerary

    # ========================================================================
    # MAIN OPTIMIZATION
    # ========================================================================

    def _validate_final_schedule(
        self,
        itinerary: Dict[str, Any],
        requested_days: int,
        expected_count: int,
        expected_ids: Optional[set] = None,
    ) -> None:
        """Reject GA output that changes days, attractions, or hard time rules."""
        days = self._get_days(itinerary)
        if len(days) != requested_days:
            raise RuntimeError("ItineraryGA changed the requested duration.")
        flattened = []
        seen = set()
        for day in days:
            items = self._get_day_items(day)
            flattened.extend(items)
            for item in items:
                item_id = self._get_id(item)
                if item_id in seen:
                    raise RuntimeError("ItineraryGA produced a duplicate attraction.")
                seen.add(item_id)
        if len(flattened) != expected_count:
            raise RuntimeError(f"ItineraryGA scheduled {len(flattened)} attractions; expected {expected_count}.")
        if expected_ids is not None and seen != {str(value) for value in expected_ids}:
            raise RuntimeError("ItineraryGA changed the selected attraction set.")

        for day in days:
            previous_end = None
            items = self._get_day_items(day)
            if len(items) > DEFAULT_MAX_DAILY_ATTRACTIONS:
                raise RuntimeError("ItineraryGA exceeded the daily attraction limit.")
            for item in items:
                try:
                    start = datetime.strptime(item["start_time"], "%I:%M %p")
                    end = datetime.strptime(item["end_time"], "%I:%M %p")
                except (KeyError, TypeError, ValueError) as exc:
                    raise RuntimeError("ItineraryGA produced an invalid activity time.") from exc
                start_hour = start.hour + start.minute / 60
                end_hour = end.hour + end.minute / 60
                if start >= end or start_hour < DEFAULT_START_HOUR or end_hour > DEFAULT_END_HOUR:
                    raise RuntimeError("An activity falls outside the daily schedule window.")
                if not (end_hour <= DEFAULT_LUNCH_START or start_hour >= DEFAULT_LUNCH_END):
                    raise RuntimeError("An activity overlaps the lunch break.")
                if previous_end is not None and start_hour < previous_end:
                    raise RuntimeError("ItineraryGA produced overlapping activities.")
                previous_end = end_hour

    def optimize(
        self,
        itinerary: Any,
        requested_interests: Optional[
            List[str]
        ] = None,
    ) -> Dict[str, Any]:

        original = copy.deepcopy(
            itinerary
        )

        days = self._get_days(
            original
        )

        if not days:

            return {
                "optimized": False,
                "reason": (
                    "No itinerary days found."
                ),
                "itinerary": original,
            }

        attractions, day_sizes = (
            self._flatten_itinerary(
                original
            )
        )

        if len(attractions) < 2:

            return {
                "optimized": False,
                "reason": (
                    "Not enough attractions "
                    "for GA optimization."
                ),
                "itinerary": original,
            }

        # ----------------------------------------------------
        # Preserve original count.
        # ----------------------------------------------------

        original_attraction_count = (
            len(attractions)
        )

        # ----------------------------------------------------
        # Initial population.
        # ----------------------------------------------------

        population = (
            self._create_initial_population(
                attractions
            )
        )

        best_chromosome = (
            copy.deepcopy(
                attractions
            )
        )

        best_fitness = self._fitness(
            best_chromosome,
            day_sizes,
            requested_interests,
        )

        history = []

        # ----------------------------------------------------
        # GA evolution.
        # ----------------------------------------------------

        for generation in range(
            self.generations
        ):

            fitnesses = [
                self._fitness(
                    chromosome,
                    day_sizes,
                    requested_interests,
                )
                for chromosome in population
            ]

            best_index = max(
                range(
                    len(population)
                ),
                key=lambda index:
                    fitnesses[index],
            )

            generation_best = (
                fitnesses[
                    best_index
                ]
            )

            if (
                generation_best
                > best_fitness
            ):

                best_fitness = (
                    generation_best
                )

                best_chromosome = (
                    copy.deepcopy(
                        population[
                            best_index
                        ]
                    )
                )

            history.append(
                generation_best
            )

            # ------------------------------------------------
            # Elitism.
            # ------------------------------------------------

            ranked = sorted(
                range(
                    len(population)
                ),
                key=lambda index:
                    fitnesses[index],
                reverse=True,
            )

            next_population = [
                copy.deepcopy(
                    population[index]
                )
                for index in ranked[
                    :self.elite_size
                ]
            ]

            # ------------------------------------------------
            # Children.
            # ------------------------------------------------

            while len(
                next_population
            ) < self.population_size:

                parent_a = (
                    self._tournament_selection(
                        population,
                        fitnesses,
                    )
                )

                parent_b = (
                    self._tournament_selection(
                        population,
                        fitnesses,
                    )
                )

                child = (
                    self._crossover(
                        parent_a,
                        parent_b,
                    )
                )

                child = (
                    self._mutate(
                        child
                    )
                )

                next_population.append(
                    child
                )

            population = (
                next_population
            )

        # ----------------------------------------------------
        # Convert chromosome to days.
        # ----------------------------------------------------

        optimized_days = (
            self._build_days_from_chromosome(
                best_chromosome,
                day_sizes,
            )
        )

        # ----------------------------------------------------
        # SAFETY CHECK:
        # GA must preserve every attraction.
        # ----------------------------------------------------

        optimized_count = sum(
            len(day)
            for day in optimized_days
        )

        if (
            optimized_count
            != original_attraction_count
        ):

            # Fall back to original attraction
            # allocation rather than losing data.
            optimized_days = (
                self._build_days_from_chromosome(
                    attractions,
                    day_sizes,
                )
            )

        optimized_itinerary = (
            copy.deepcopy(
                original
            )
        )

        # ----------------------------------------------------
        # FINAL SCHEDULE REBUILD
        # ----------------------------------------------------

        optimized_itinerary = (
            self._reschedule_optimized_itinerary(
                optimized_itinerary,
                optimized_days,
            )
        )

        expected_ids = {self._get_id(item) for item in attractions}
        self._validate_final_schedule(
            optimized_itinerary,
            requested_days=len(days),
            expected_count=original_attraction_count,
            expected_ids=expected_ids,
        )

        # ----------------------------------------------------
        # Final count safety check.
        # ----------------------------------------------------

        final_count = (
            optimized_itinerary.get(
                "total_attractions",
                0,
            )
        )

        if (
            final_count
            != original_attraction_count
        ):

            raise RuntimeError(
                "ItineraryGA lost attractions "
                f"during scheduling: "
                f"expected "
                f"{original_attraction_count}, "
                f"got {final_count}."
            )

        # ----------------------------------------------------
        # GA metadata.
        # ----------------------------------------------------

        original_fitness = (
            self._fitness(
                attractions,
                day_sizes,
                requested_interests,
            )
        )

        optimized_fitness = (
            self._fitness(
                best_chromosome,
                day_sizes,
                requested_interests,
            )
        )

        optimized_itinerary[
            "ga_optimization"
        ] = {

            "algorithm":
                "Genetic Algorithm",

            "population_size":
                self.population_size,

            "generations":
                self.generations,

            "mutation_rate":
                self.mutation_rate,

            "crossover_rate":
                self.crossover_rate,

            "original_fitness":
                round(
                    original_fitness,
                    4,
                ),

            "optimized_fitness":
                round(
                    optimized_fitness,
                    4,
                ),

            "fitness_improvement":
                round(
                    optimized_fitness
                    - original_fitness,
                    4,
                ),

            "attractions_before":
                original_attraction_count,

            "attractions_after":
                final_count,

            "attractions_preserved":
                (
                    final_count
                    == original_attraction_count
                ),

            "history": [
                round(
                    value,
                    4,
                )
                for value in history
            ],
        }

        return {

            "optimized": True,

            "itinerary":
                optimized_itinerary,

            "original_fitness":
                original_fitness,

            "optimized_fitness":
                optimized_fitness,
        }

    # ========================================================================
    # COMPARISON
    # ========================================================================

    def print_comparison(
        self,
        original,
        optimized,
        requested_interests=None,
    ) -> None:

        original_days = (
            self._get_days(
                original
            )
        )

        optimized_days = (
            self._get_days(
                optimized
            )
        )

        print()

        print(
            "=" * 80
        )

        print(
            "ITINERARY GA - OPTIMIZATION RESULT"
        )

        print(
            "=" * 80
        )

        print(
            f"Original days  : "
            f"{len(original_days)}"
        )

        print(
            f"Optimized days : "
            f"{len(optimized_days)}"
        )

        print()

        for index, day in enumerate(
            optimized_days,
            start=1,
        ):

            items = (
                self._get_day_items(
                    day
                )
            )

            print(
                f"Day {index}"
            )

            print(
                "-" * 60
            )

            for item in items:

                print(
                    f"{item.get('start_time', '')}"
                    f" - "
                    f"{item.get('end_time', '')}"
                    f" | "
                    f"{self._get_name(item)}"
                )

        print(
            "=" * 80
        )


# ============================================================================
# DIRECT MODULE TEST
# ============================================================================

if __name__ == "__main__":

    print(
        "=" * 80
    )

    print(
        "SMARTTRIP AI - ITINERARY GENETIC ALGORITHM"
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
