# Itinerary Genetic Algorithm for Smart Trip AI.
# This module takes the initial day-by-day plan from GreedyScheduler and evolves better attraction orderings across trip days.
# It uses tournament selection, order crossover, swap mutation, and elitism to cut travel distance while keeping high interest coverage and variety.
# After evolution, it reschedules each day's exact visit times around the 1:00 PM to 2:00 PM lunch break and validates every time window.

import copy
import math
import os
import random
import sys
from datetime import datetime

from itertools import permutations
from typing import Any, Dict, List, Optional, Tuple


# Locate the root ai_agent directory and insert it into sys.path so internal package imports work anywhere.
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


# Default Genetic Algorithm hyperparameters and daily time-window constraints for itinerary evolution.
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


# Safely parses a number or comma-formatted string into a float, returning default if conversion fails.
# Takes value and default float, and returns the parsed float value.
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


# Safely converts any value into a stripped string, returning an empty string when value is None.
# Takes value of any type and returns a trimmed string.
def safe_text(
    value: Any,
) -> str:

    if value is None:
        return ""

    return str(value).strip()


# Converts a decimal clock hour (like 14.25) into a readable 12-hour AM/PM label (like "2:15 PM").
# Takes decimal_hour as a float and returns the formatted clock string.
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

    # Roll 60 rounded minutes cleanly into the next hour.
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


# Calculates the great-circle distance in kilometers between two GPS latitude/longitude points using the Haversine formula.
# Takes two coordinate pairs (latitude_1, longitude_1, latitude_2, longitude_2) and returns distance in km (or 0.0 on invalid input).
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

    # Convert degree coordinates to radians and apply the spherical Haversine equation on Earth's 6,371 km radius.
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


# Genetic Algorithm optimizer that reorders scheduled attractions across days to minimize travel distance and maximize trip quality.
class ItineraryGA:

    # Initializes the ItineraryGA optimizer with validated population size, generation count, rates, elite count, and random seed.
    # Stores bounded evolutionary parameters and creates a seeded random number generator.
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


    # Extracts the list of day dictionaries from an itinerary dictionary or list.
    # Takes the itinerary object and returns the list of days (or an empty list if missing).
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

    # Extracts the scheduled attraction items list from a single day dictionary.
    # Checks standard keys like "items", "activities", and "attractions", returning the matching list.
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

    # Returns a unique string identifier for an attraction item so crossover can prevent duplicates.
    # Checks "attraction_id", "id", and "place_id", falling back to the attraction's name.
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

    # Reads the human-readable name of an attraction dictionary.
    # Checks common name fields and returns the attraction title (or "Unknown Attraction").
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

    # Reads the numeric recommendation score of an attraction item.
    # Takes an item dictionary and returns its score as a float (or 0.0 if absent).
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

    # Reads the expected visit duration in hours for an attraction, clamped between 0.5 and 4.0 hours.
    # Handles numeric hours or text strings (including minutes) and returns bounded hours.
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

    # Extracts normalized lowercase interest tags from an attraction's matched_interests field.
    # Supports lists, tuples, sets, or comma-separated strings and returns a list of lowercase strings.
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

    # Extracts GPS latitude and longitude floats from an attraction dictionary.
    # Checks common coordinate key names and returns a (latitude, longitude) tuple (with None for missing values).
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


    # Computes the Haversine distance in kilometers between two consecutive attraction items.
    # Takes first and second attraction dictionaries and returns distance in km (or 0.0 if coordinates are missing).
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

    # Estimates travel time in hours between two attractions using 25 km/h average road speed and a 0.10-hour minimum.
    # Takes first and second attraction dictionaries and returns travel duration in hours.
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


    # Sums total sightseeing visit hours across all attractions scheduled on a single day.
    # Takes a day list of attraction dicts and returns total visit hours.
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

    # Sums travel hours between consecutive attractions within a single day.
    # Takes a day list of attraction dicts and returns total intra-day travel hours.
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

    # Sums total road distance in kilometers between consecutive attractions within a single day.
    # Takes a day list of attraction dicts and returns total intra-day distance in km.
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


    # Flattens a multi-day itinerary into one ordered chromosome list of attractions plus the attraction count per day.
    # Takes the itinerary object and returns (attractions_list, day_sizes_list).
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

    # Slices a flat attraction chromosome back into daily attraction lists according to day_sizes.
    # Takes chromosome and day_sizes and returns a list of daily attraction lists.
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


    # Creates the starting GA population: keeps the GreedyScheduler ordering as chromosome 0 and shuffles copies for the rest.
    # Takes the initial attractions list and returns a list of permutation chromosomes of length population_size.
    def _create_initial_population(
        self,
        attractions: List[Dict[str, Any]],
    ) -> List[
        List[Dict[str, Any]]
    ]:

        population = []

        # Preserve the original greedy sequence as the first chromosome so GA never starts worse than the baseline.
        base = copy.deepcopy(
            attractions
        )

        population.append(
            copy.deepcopy(
                base
            )
        )

        # Generate diverse random permutations of the same attractions for the remaining population slots.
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


    # Selects a parent chromosome by sampling a small random group (default 3) and picking the one with the highest fitness.
    # Takes population, fitnesses list, and tournament_size, and returns a deep copy of the winning chromosome.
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


    # Performs Order Crossover (OX) on two parent permutations so the child inherits a contiguous slice from parent_a and fills remaining unique attractions in parent_b's order.
    # Takes parent_a and parent_b chromosomes and returns a valid duplicate-free child permutation.
    def _crossover(
        self,
        parent_a,
        parent_b,
    ):

        if len(parent_a) < 2:
            return copy.deepcopy(
                parent_a
            )

        # Skip crossover and copy parent_a unchanged if the random roll exceeds crossover_rate.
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

        # Copy a random contiguous slice [start:end] from parent_a into the child at the exact same positions.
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

        # Fill all empty slots in order using attractions from parent_b that are not yet in the child.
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


    # Performs swap mutation by randomly exchanging two attraction positions in the chromosome with probability mutation_rate.
    # Takes a chromosome list and returns the mutated (or unchanged) permutation copy.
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

        # Pick two distinct positions and swap them to explore new intra-day or cross-day groupings.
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


    # Evaluates how good a candidate itinerary ordering is by rewarding recommendation quality, interest coverage, and category variety while penalizing travel distance and daily time overruns.
    # Takes chromosome, day_sizes, and optional requested_interests; returns the scalar fitness score.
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


        # Reward high average attraction recommendation scores.
        scores = [
            self._get_score(item)
            for item in chromosome
        ]

        if scores:

            total_score += (
                sum(scores)
                / len(scores)
            ) * 40.0


        # Reward covering as many of the traveler's requested interests as possible.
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


        # Check each day's visit hours, travel hours, and total window hours, subtracting penalties for overloaded days.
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


        # Penalize total road distance and total travel time so compact routes score higher.
        total_score -= (
            total_distance * 0.35
        )

        total_score -= (
            total_travel * 4.0
        )


        # Add a small diversity bonus for covering up to 5 distinct attraction categories.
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


    # Assigns exact arrival and departure clock times to a candidate ordering for one day while enforcing lunch and closing-hour rules.
    # Takes an ordered items list and day dictionary; returns (scheduled_items, total_distance, total_travel, total_visit) or None if past 6:00 PM.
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

        # Step through each attraction in order, calculating leg travel time, pushing past the lunch window when needed, and checking 6:00 PM cutoff.
        for original_item in items:

            item = copy.deepcopy(
                original_item
            )

            item_lat, item_lon = (
                self._get_coordinates(
                    item
                )
            )


            # Travel-time check: compute Haversine leg distance and divide by road speed (minimum 6 minutes).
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


            arrival_time = (
                current_time
                + travel_time
            )


            # Lunch-window check: postpone visit start to 2:00 PM if arrival or sightseeing crosses the 1:00 PM - 2:00 PM lunch hour.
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


            # Daily window check: reject this permutation (return None) if sightseeing runs past 6:00 PM.
            if (
                visit_end
                > DEFAULT_END_HOUR
            ):

                return None


            # Record updated order number, distances, formatted start/end times, and advance the day clock.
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

    # Searches all intra-day permutations (up to 6! = 720) to find the valid ordering with the lowest travel distance and time cost.
    # Takes a day's items list and day metadata dict; returns (scheduled_items, total_distance, total_travel, total_visit).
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

        if len(items) <= 1:

            result = self._schedule_order(
                items,
                day,
            )

            if result is not None:
                return result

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


        # Test every permutation of this day's stops and pick the feasible order with minimum route cost.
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

            cost = (
                distance
                + travel * 10.0
            )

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


        # Fallback: if no permutation fits before 6:00 PM, sort by score and assign sequential times so no attraction is lost.
        if best_result is None:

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


    # Rebuilds a single day dictionary using the best intra-day attraction ordering and updated daily summary metrics.
    # Takes items list and original day dict, and returns the updated day dictionary.
    def _reschedule_day(
        self,
        items: List[Dict[str, Any]],
        day: Dict[str, Any],
    ) -> Dict[str, Any]:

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

    # Reschedules every day in the GA-evolved itinerary and recomputes trip-wide distance, travel, and visit totals.
    # Takes optimized_itinerary dict and optimized_days list, and returns the refreshed itinerary dictionary.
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


    # Strictly verifies that the final GA itinerary preserved all attractions, has no duplicates, obeys 9 AM - 6 PM hours, and never overlaps lunch.
    # Takes itinerary, requested_days, expected_count, and expected_ids; raises RuntimeError if any scheduling invariant fails.
    def _validate_final_schedule(
        self,
        itinerary: Dict[str, Any],
        requested_days: int,
        expected_count: int,
        expected_ids: Optional[set] = None,
    ) -> None:
        # Check day count, duplicate IDs, and exact preservation of the input attraction set.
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

        # Check every scheduled stop's clock times against the 9:00 AM - 6:00 PM window, 1:00 PM - 2:00 PM lunch break, and non-overlap rule.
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

    # Runs the complete Itinerary Genetic Algorithm to evolve better attraction orderings, reschedule daily times, and validate constraints.
    # Takes an initial itinerary and optional requested_interests list; returns optimization status, fitness scores, and the improved itinerary.
    def optimize(
        self,
        itinerary: Any,
        requested_interests: Optional[
            List[str]
        ] = None,
    ) -> Dict[str, Any]:

        # Flatten the input itinerary and verify there are days and at least 2 attractions to reorder.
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


        original_attraction_count = (
            len(attractions)
        )


        # Build the initial population starting with the GreedyScheduler baseline and evaluate initial fitness.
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


        # Main GA loop: evaluate fitness, keep elite chromosomes, and breed new permutations via tournament selection, OX crossover, and swap mutation.
        for generation in range(
            self.generations
        ):

            # Score every permutation chromosome in the current generation.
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

            # Update the global best chromosome whenever a higher fitness is achieved.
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


            # Elitism: preserve the top elite_size permutations directly in the next generation.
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


            # Fill remaining population slots using tournament selection, Order Crossover, and swap mutation.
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


        # Slice the winning chromosome back into daily lists, reschedule exact AM/PM visit times, and validate every constraint.
        optimized_days = (
            self._build_days_from_chromosome(
                best_chromosome,
                day_sizes,
            )
        )


        optimized_count = sum(
            len(day)
            for day in optimized_days
        )

        if (
            optimized_count
            != original_attraction_count
        ):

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


        # Compute before-and-after fitness scores and attach GA optimization metadata to the returned itinerary.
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


    # Prints a readable day-by-day summary of the optimized itinerary and its scheduled time slots to stdout.
    # Takes original and optimized itinerary dicts (plus optional requested_interests) and prints formatted output.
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


# Quick smoke-check banner printed when itinerary_ga.py is run directly from the terminal.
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
