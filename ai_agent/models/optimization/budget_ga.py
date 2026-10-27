"""
SmartTrip AI - Budget Genetic Algorithm

Optimizes the estimated budget of an itinerary.

Pipeline:

    RecommendationRanker
            ↓
    GreedyScheduler
            ↓
    ItineraryGA
            ↓
    BudgetGA
            ↓
    Budget-optimized itinerary

The Budget GA does NOT replace recommendation or itinerary generation.

Its responsibility is to estimate and optimize the allocation of:

    - Accommodation
    - Food
    - Transport
    - Attractions / Activities
    - Miscellaneous

All monetary values are NPR.

Accommodation integration is backward-compatible:
    - Existing callers can continue using the old cost-per-night model.
    - When AccommodationService data is supplied, the real selected
      accommodation cost is used as a fixed cost.
"""

import copy
import math
import os
import random
import sys
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


# ============================================================================
# PROJECT PATH
# ============================================================================

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
AI_AGENT_DIR = os.path.abspath(
    os.path.join(CURRENT_DIR, "..", "..")
)

if AI_AGENT_DIR not in sys.path:
    sys.path.insert(0, AI_AGENT_DIR)


# ============================================================================
# DATA PATH
# ============================================================================

DATA_DIR = os.path.join(
    AI_AGENT_DIR,
    "data",
    "processed",
)

FOOD_FILE = os.path.join(
    DATA_DIR,
    "food.csv",
)


# ============================================================================
# DEFAULT GA CONFIGURATION
# ============================================================================

DEFAULT_POPULATION_SIZE = 40
DEFAULT_GENERATIONS = 80
DEFAULT_MUTATION_RATE = 0.15
DEFAULT_CROSSOVER_RATE = 0.85
DEFAULT_ELITE_SIZE = 4

DEFAULT_FOOD_COST_PER_PERSON_PER_DAY = 1200.0
DEFAULT_ACCOMMODATION_COST_PER_ROOM_PER_NIGHT = 3000.0
DEFAULT_TRANSPORT_COST_PER_PERSON_PER_DAY = 800.0
DEFAULT_MISC_COST_PER_PERSON_PER_DAY = 300.0

DEFAULT_MIN_ATTRACTION_COST = 0.0

# Default budget allocation targets.
DEFAULT_ALLOCATION = {
    "accommodation": 0.35,
    "food": 0.25,
    "transport": 0.15,
    "attractions": 0.15,
    "miscellaneous": 0.10,
}


# ============================================================================
# HELPERS
# ============================================================================

def safe_float(
    value: Any,
    default: float = 0.0,
) -> float:
    """Safely convert a value to float."""

    if value is None:
        return default

    try:

        if isinstance(value, str):

            text = value.strip()

            if not text:
                return default

            text = (
                text.replace(",", "")
                .replace("NPR", "")
                .replace("Rs.", "")
                .replace("Rs", "")
                .strip()
            )

            # Handle simple ranges.
            if "-" in text:

                parts = text.split("-")

                numbers = []

                for part in parts:

                    try:
                        numbers.append(
                            float(part.strip())
                        )
                    except ValueError:
                        pass

                if numbers:
                    return sum(numbers) / len(numbers)

            return float(text)

        return float(value)

    except (
        ValueError,
        TypeError,
    ):
        return default


def clamp(
    value: float,
    minimum: float,
    maximum: float,
) -> float:
    """Clamp value between minimum and maximum."""

    return max(
        minimum,
        min(maximum, value),
    )


# ============================================================================
# BUDGET GENETIC ALGORITHM
# ============================================================================

class BudgetGA:
    """
    Genetic Algorithm for budget optimization.

    A chromosome contains spending allocation percentages:

        accommodation
        food
        transport
        attractions
        miscellaneous

    The GA finds an allocation that satisfies the user's budget while
    maintaining reasonable spending proportions.

    Accommodation behavior:

        OLD:
            accommodation_cost_per_night
            × rooms
            × nights

        NEW:
            When accommodation_result is supplied, the actual selected
            accommodation cost from AccommodationService is treated as
            a fixed real-world cost.

            The remaining budget is then available to the existing
            budget optimization logic.

    The original five-category chromosome is intentionally preserved.
    """

    CATEGORIES = [
        "accommodation",
        "food",
        "transport",
        "attractions",
        "miscellaneous",
    ]

    def __init__(
        self,
        population_size: int = DEFAULT_POPULATION_SIZE,
        generations: int = DEFAULT_GENERATIONS,
        mutation_rate: float = DEFAULT_MUTATION_RATE,
        crossover_rate: float = DEFAULT_CROSSOVER_RATE,
        elite_size: int = DEFAULT_ELITE_SIZE,
        random_seed: int = 42,
        food_cost_per_person_per_day: float = (
            DEFAULT_FOOD_COST_PER_PERSON_PER_DAY
        ),
        accommodation_cost_per_room_per_night: float = (
            DEFAULT_ACCOMMODATION_COST_PER_ROOM_PER_NIGHT
        ),
        transport_cost_per_person_per_day: float = (
            DEFAULT_TRANSPORT_COST_PER_PERSON_PER_DAY
        ),
        miscellaneous_cost_per_person_per_day: float = (
            DEFAULT_MISC_COST_PER_PERSON_PER_DAY
        ),
    ):
        self.population_size = max(
            4,
            population_size,
        )

        self.generations = max(
            1,
            generations,
        )

        self.mutation_rate = clamp(
            mutation_rate,
            0.0,
            1.0,
        )

        self.crossover_rate = clamp(
            crossover_rate,
            0.0,
            1.0,
        )

        self.elite_size = max(
            1,
            min(
                elite_size,
                self.population_size - 1,
            ),
        )

        self.random = random.Random(
            random_seed
        )

        self.food_cost_per_person_per_day = (
            max(
                0.0,
                food_cost_per_person_per_day,
            )
        )

        self.accommodation_cost_per_room_per_night = (
            max(
                0.0,
                accommodation_cost_per_room_per_night,
            )
        )

        self.transport_cost_per_person_per_day = (
            max(
                0.0,
                transport_cost_per_person_per_day,
            )
        )

        self.miscellaneous_cost_per_person_per_day = (
            max(
                0.0,
                miscellaneous_cost_per_person_per_day,
            )
        )

        # Load food data if available.
        self.food_df = self._load_food_data()

    # ========================================================================
    # DATA
    # ========================================================================

    def _load_food_data(self) -> pd.DataFrame:
        """Load processed food data."""

        if not os.path.exists(FOOD_FILE):
            return pd.DataFrame()

        try:

            df = pd.read_csv(
                FOOD_FILE
            )

            df.columns = [
                str(column)
                .strip()
                .lower()
                for column in df.columns
            ]

            return df

        except Exception:
            return pd.DataFrame()

    # ========================================================================
    # ITINERARY EXTRACTION
    # ========================================================================

    def _get_days(
        self,
        itinerary: Any,
    ) -> List[Dict[str, Any]]:
        """Extract itinerary days."""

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
    ) -> List[Any]:
        """Extract itinerary items."""

        if not isinstance(
            day,
            dict,
        ):
            return []

        for key in (
            "attractions",
            "schedule",
            "items",
            "activities",
            "places",
            "visits",
        ):

            value = day.get(key)

            if isinstance(
                value,
                list,
            ):
                return value

        return []

    def _get_name(
        self,
        item: Any,
    ) -> str:
        """Get attraction/activity name."""

        if isinstance(
            item,
            str,
        ):
            return item

        if not isinstance(
            item,
            dict,
        ):
            return "Unknown"

        for key in (
            "attraction_name",
            "activity_name",
            "name",
            "title",
            "place_name",
        ):

            value = item.get(key)

            if value is not None:
                return str(value)

        return "Unknown"

    # ========================================================================
    # COST EXTRACTION
    # ========================================================================

    def _get_attraction_cost(
        self,
        item: Any,
    ) -> Optional[float]:
        """
        Extract attraction/activity cost.

        Returns None when no price is present; unknown fees are not free.
        """

        if not isinstance(
            item,
            dict,
        ):
            return None

        for key in (
            "estimated_cost_npr",
            "average_cost_npr",
            "cost_npr",
            "entry_fee_npr",
            "entry_fee",
            "estimated_cost",
            "cost",
        ):

            if key not in item:
                continue

            value = safe_float(
                item.get(key),
                0.0,
            )

            if value >= 0:
                return value

        return None

    def _get_destination(
        self,
        itinerary: Any,
    ) -> Optional[str]:
        """Try to determine itinerary destination."""

        if isinstance(
            itinerary,
            dict,
        ):

            for key in (
                "destination",
                "destination_name",
            ):

                value = itinerary.get(key)

                if value:
                    return str(value)

        return None

    # ========================================================================
    # ACCOMMODATION EXTRACTION
    # ========================================================================

    def _extract_accommodation_result(
    self,
    accommodation_result: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Normalize accommodation data returned by AccommodationService.

        Supports the exact AccommodationService response fields:

            hotel_name
            room_name
            capacity_per_room
            rooms
            nights
            price_per_night_npr
            nightly_cost_npr
            total_cost_npr
            price_source

        Also keeps compatibility with older/alternate field names.
        """

        if not accommodation_result:
            return {
                "hotel_name": None,
                "room_name": None,
                "capacity": None,
                "rooms": 1,
                "price_per_night": 0.0,
                "nights": 0,
                "total_cost": 0.0,
                "price_source": None,
            }

        # ------------------------------------------------------------
        # Rooms
        # ------------------------------------------------------------

        rooms = max(
            1,
            int(
                safe_float(
                    accommodation_result.get(
                        "rooms",
                        1,
                    ),
                    1.0,
                )
            ),
        )

        # ------------------------------------------------------------
        # Capacity
        #
        # AccommodationService uses:
        #     capacity_per_room
        #
        # Keep capacity as the normalized internal field.
        # ------------------------------------------------------------

        capacity_value = accommodation_result.get(
            "capacity_per_room",
            accommodation_result.get(
                "capacity",
            ),
        )

        capacity = None

        if capacity_value is not None:

            parsed_capacity = safe_float(
                capacity_value,
                0.0,
            )

            if parsed_capacity > 0:
                capacity = int(
                    parsed_capacity
                )

        # ------------------------------------------------------------
        # Price per night
        #
        # AccommodationService uses:
        #     price_per_night_npr
        #
        # Fallbacks preserve compatibility.
        # ------------------------------------------------------------

        price_per_night = safe_float(
            accommodation_result.get(
                "price_per_night_npr",
                accommodation_result.get(
                    "actual_price_npr",
                    accommodation_result.get(
                        "nightly_cost_npr",
                        accommodation_result.get(
                            "price_per_night",
                            accommodation_result.get(
                                "price_npr",
                                0.0,
                            ),
                        ),
                    ),
                ),
            ),
            0.0,
        )

        # ------------------------------------------------------------
        # Nights
        # ------------------------------------------------------------

        nights = max(
            0,
            int(
                safe_float(
                    accommodation_result.get(
                        "nights",
                        0,
                    ),
                    0.0,
                )
            ),
        )

        # ------------------------------------------------------------
        # Total accommodation cost
        #
        # AccommodationService uses:
        #     total_cost_npr
        # ------------------------------------------------------------

        total_cost = safe_float(
            accommodation_result.get(
                "total_cost_npr",
                accommodation_result.get(
                    "total_cost",
                    accommodation_result.get(
                        "total",
                        0.0,
                    ),
                ),
            ),
            0.0,
        )

        # ------------------------------------------------------------
        # Fallback calculation
        #
        # If total was not supplied but nightly price, rooms and nights
        # are available, calculate it.
        # ------------------------------------------------------------

        if (
            total_cost <= 0
            and price_per_night > 0
            and nights > 0
        ):

            total_cost = (
                price_per_night
                * rooms
                * nights
            )

        return {
            "hotel_name": accommodation_result.get(
                "hotel_name"
            ),

            "room_name": accommodation_result.get(
                "room_name"
            ),

            "capacity": capacity,

            "rooms": rooms,

            "price_per_night": price_per_night,

            "nights": nights,

            "total_cost": total_cost,

            "price_source": accommodation_result.get(
                "price_source",
                "Yatra For Fun",
            ),
        }
    # ========================================================================
    # FOOD ESTIMATION
    # ========================================================================

    def _estimate_food_cost(
        self,
        destination: Optional[str],
        number_of_days: int,
        travelers: int,
    ) -> float:
        """
        Estimate food cost.

        Uses food.csv when possible.

        Otherwise uses the configured default.
        """

        if (
            travelers <= 0
            or number_of_days <= 0
        ):
            return 0.0

        # ------------------------------------------------------------
        # Try dataset first.
        # ------------------------------------------------------------

        if not self.food_df.empty:

            cost_column = None

            for column in (
                "average_cost_npr",
                "avg_cost",
                "cost_npr",
                "estimated_cost_npr",
            ):

                if column in self.food_df.columns:
                    cost_column = column
                    break

            if cost_column:

                df = self.food_df.copy()

                # Destination filtering.
                if destination:

                    destination_text = (
                        str(destination)
                        .strip()
                        .lower()
                    )

                    destination_columns = [
                        column
                        for column in (
                            "destination_name",
                            "destination",
                        )
                        if column in df.columns
                    ]

                    if destination_columns:

                        mask = pd.Series(
                            False,
                            index=df.index,
                        )

                        for column in destination_columns:

                            mask = (
                                mask
                                | df[column]
                                .astype(str)
                                .str.lower()
                                .str.contains(
                                    destination_text,
                                    na=False,
                                )
                            )

                        destination_df = df[
                            mask
                        ]

                        if not destination_df.empty:
                            df = destination_df

                costs = pd.to_numeric(
                    df[cost_column],
                    errors="coerce",
                ).dropna()

                costs = costs[
                    costs > 0
                ]

                if not costs.empty:

                    average_meal_cost = float(
                        costs.mean()
                    )

                    # Dataset food entries generally represent
                    # individual food/meal experiences.
                    meals_per_day = 3

                    return (
                        average_meal_cost
                        * meals_per_day
                        * travelers
                        * number_of_days
                    )

        # ------------------------------------------------------------
        # Fallback.
        # ------------------------------------------------------------

        return (
            self.food_cost_per_person_per_day
            * travelers
            * number_of_days
        )

    # ========================================================================
    # BASE BUDGET
    # ========================================================================

    def estimate_base_budget(
        self,
        itinerary: Any,
        travelers: int = 1,
        rooms: int = 1,
        accommodation_cost_per_night: Optional[float] = None,
        transport_cost_per_day: Optional[float] = None,
        food_cost_per_person_per_day: Optional[float] = None,
        miscellaneous_cost_per_person_per_day: Optional[float] = None,
        accommodation_result: Optional[Dict[str, Any]] = None,
        transportation_result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Estimate the initial trip budget.

        Backward compatibility:
            If accommodation_result is not supplied, the original
            accommodation_cost_per_night behavior is used.

        New behavior:
            If accommodation_result is supplied and contains a real
            accommodation total, that real cost is used.
        """

        days = self._get_days(
            itinerary
        )

        number_of_days = max(
            1,
            len(days),
        )

        travelers = max(
            1,
            int(travelers),
        )

        rooms = max(
            1,
            int(rooms),
        )

        nights = max(
            1,
            number_of_days - 1,
        )

        # ------------------------------------------------------------
        # Accommodation.
        # ------------------------------------------------------------

        accommodation_info = (
            self._extract_accommodation_result(
                accommodation_result
            )
        )

        if accommodation_info["total_cost"] > 0:

            accommodation = (
                accommodation_info["total_cost"]
            )

            # If callers did not explicitly provide rooms,
            # retain the room count selected by AccommodationService.
            if (
                accommodation_result
                and accommodation_result.get(
                    "rooms"
                ) is not None
            ):
                rooms = accommodation_info[
                    "rooms"
                ]

        else:

            accommodation_rate = (
                self.accommodation_cost_per_room_per_night
                if accommodation_cost_per_night is None
                else max(
                    0.0,
                    accommodation_cost_per_night,
                )
            )

            accommodation = (
                accommodation_rate
                * rooms
                * nights
            )

        # ------------------------------------------------------------
        # Food.
        # ------------------------------------------------------------

        if food_cost_per_person_per_day is None:

            food = self._estimate_food_cost(
                destination=self._get_destination(
                    itinerary
                ),
                number_of_days=number_of_days,
                travelers=travelers,
            )

        else:

            food = (
                max(
                    0.0,
                    food_cost_per_person_per_day,
                )
                * travelers
                * number_of_days
            )

        # ------------------------------------------------------------
        # Transport.
        # ------------------------------------------------------------

        # Real TransportationService result takes priority.
        # total_fare_npr is the official DoTM fare for one traveler.
        real_transport_fare = 0.0

        if transportation_result:
            real_transport_fare = safe_float(
                transportation_result.get(
                    "total_fare_npr",
                    0.0,
                ),
                0.0,
            )

        if transportation_result and transportation_result.get("fare_available") is False:
            # An explicit unknown fare must not silently turn into the
            # generic per-day estimate; the total is reported as excluding it.
            transport = 0.0
        elif transportation_result and transportation_result.get("fare_available") is True:
            transport = real_transport_fare * travelers
        elif real_transport_fare > 0:
            transport = (
                real_transport_fare
                * travelers
            )
        else:
            transport_rate = (
                self.transport_cost_per_person_per_day
                if transport_cost_per_day is None
                else max(
                    0.0,
                    transport_cost_per_day,
                )
            )

            transport = (
                transport_rate
                * travelers
                * number_of_days
            )

        # ------------------------------------------------------------
        # Attractions.
        # ------------------------------------------------------------

        attractions = 0.0
        unpriced_attractions = []

        for day in days:

            for item in self._get_day_items(day):

                fee = self._get_attraction_cost(item)
                if fee is None:
                    unpriced_attractions.append(
                        str(item.get("attraction_id", item.get("id", "unknown")))
                        if isinstance(item, dict)
                        else "unknown"
                    )
                else:
                    attractions += fee * travelers

        # ------------------------------------------------------------
        # Miscellaneous.
        # ------------------------------------------------------------

        misc_rate = (
            self.miscellaneous_cost_per_person_per_day
            if miscellaneous_cost_per_person_per_day is None
            else max(
                0.0,
                miscellaneous_cost_per_person_per_day,
            )
        )

        miscellaneous = (
            misc_rate
            * travelers
            * number_of_days
        )

        total = (
            accommodation
            + food
            + transport
            + attractions
            + miscellaneous
        )

        return {
            "accommodation": accommodation,
            "food": food,
            "transport": transport,
            "attractions": attractions,
            "miscellaneous": miscellaneous,
            "total": total,
            "attractions_cost_status": (
                "unknown" if unpriced_attractions and attractions == 0
                else "partial" if unpriced_attractions
                else "known"
            ),
            "unpriced_attraction_ids": unpriced_attractions,
        }

    # ========================================================================
    # NORMALIZATION
    # ========================================================================

    def _normalize_chromosome(
        self,
        chromosome: List[float],
    ) -> List[float]:
        """Normalize allocation percentages so they sum to 1."""

        total = sum(
            max(0.0, value)
            for value in chromosome
        )

        if total <= 0:
            return [
                DEFAULT_ALLOCATION[
                    category
                ]
                for category in self.CATEGORIES
            ]

        return [
            max(0.0, value) / total
            for value in chromosome
        ]

    # ========================================================================
    # POPULATION
    # ========================================================================

    def _create_initial_population(
        self,
    ) -> List[List[float]]:
        """Create initial allocation population."""

        base = [
            DEFAULT_ALLOCATION[
                category
            ]
            for category in self.CATEGORIES
        ]

        population = [
            base
        ]

        for _ in range(
            self.population_size - 1
        ):

            chromosome = [
                self.random.uniform(
                    0.05,
                    0.50,
                )
                for _ in self.CATEGORIES
            ]

            chromosome = (
                self._normalize_chromosome(
                    chromosome
                )
            )

            population.append(
                chromosome
            )

        return population

    # ========================================================================
    # FITNESS
    # ========================================================================

    def _fitness(
        self,
        chromosome: List[float],
        base_budget: Dict[str, float],
        user_budget: float,
        fixed_accommodation_cost: float = 0.0,
        fixed_transport_cost: float = 0.0,
    ) -> float:
        """
        Evaluate a budget allocation.

        Higher is better.

        The original fitness structure is preserved.

        When a real accommodation result is supplied, accommodation is
        treated as a fixed cost and the remaining budget is evaluated
        against the other categories. This prevents the GA from inventing
        a different hotel price for the selected hotel.
        """

        allocation = (
            self._normalize_chromosome(
                chromosome
            )
        )

        baseline_total = max(
            1.0,
            base_budget["total"],
        )

        budget = max(
            1.0,
            user_budget,
        )

        # ------------------------------------------------------------
        # Allocation cost.
        # ------------------------------------------------------------

        allocated_cost = {
            category: (
                allocation[index]
                * baseline_total
            )
            for index, category in enumerate(
                self.CATEGORIES
            )
        }

        # ------------------------------------------------------------
        # Real accommodation is fixed.
        #
        # The chromosome still contains the accommodation gene for
        # backward compatibility, but when a real accommodation result
        # exists, the selected hotel's actual cost is not changed by GA.
        # ------------------------------------------------------------

        if fixed_accommodation_cost > 0:

            allocated_cost[
                "accommodation"
            ] = fixed_accommodation_cost

        # Real transportation fare is also fixed.
        # The GA must never replace the official DoTM fare with an estimate.
        if fixed_transport_cost > 0:

            allocated_cost[
                "transport"
            ] = fixed_transport_cost

        total = sum(
            allocated_cost.values()
        )

        fitness = 100.0

        # ------------------------------------------------------------
        # Budget constraint.
        # ------------------------------------------------------------

        if total > budget:

            over_budget = (
                total - budget
            )

            fitness -= (
                over_budget
                / budget
                * 120.0
            )

        else:

            remaining = (
                budget - total
            )

            utilization = (
                total / budget
            )

            fitness += (
                utilization
                * 15.0
            )

            if utilization < 0.50:

                fitness -= (
                    0.50 - utilization
                ) * 30.0

        # ------------------------------------------------------------
        # Baseline alignment.
        # ------------------------------------------------------------

        baseline_allocation = []

        for category in self.CATEGORIES:

            baseline_value = (
                base_budget.get(
                    category,
                    0.0,
                )
            )

            baseline_allocation.append(
                baseline_value
            )

        baseline_sum = sum(
            baseline_allocation
        )

        if baseline_sum > 0:

            baseline_allocation = [
                value / baseline_sum
                for value in baseline_allocation
            ]

            # If accommodation is fixed, compare the actual fixed
            # accommodation proportion rather than the chromosome's
            # accommodation gene.
            effective_allocation = (
                allocation.copy()
            )

            if fixed_accommodation_cost > 0:

                effective_allocation[
                    self.CATEGORIES.index(
                        "accommodation"
                    )
                ] = (
                    fixed_accommodation_cost
                    / max(
                        1.0,
                        total,
                    )
                )

            if fixed_transport_cost > 0:

                effective_allocation[
                    self.CATEGORIES.index(
                        "transport"
                    )
                ] = (
                    fixed_transport_cost
                    / max(
                        1.0,
                        total,
                    )
                )

            effective_total = sum(
                effective_allocation
            )

            if effective_total > 0:

                effective_allocation = [
                    value / effective_total
                    for value in effective_allocation
                ]

            difference = sum(
                abs(
                    effective_allocation[index]
                    - baseline_allocation[index]
                )
                for index in range(
                    len(self.CATEGORIES)
                )
            )

            fitness -= (
                difference * 25.0
            )

        # ------------------------------------------------------------
        # Minimum category constraints.
        # ------------------------------------------------------------

        minimums = {
            "food": 0.10,
            "transport": 0.05,
            "accommodation": 0.10,
        }

        for index, category in enumerate(
            self.CATEGORIES
        ):

            minimum = minimums.get(
                category
            )

            if minimum is not None:

                if (
                    category == "accommodation"
                    and fixed_accommodation_cost > 0
                ):
                    continue

                if (
                    category == "transport"
                    and fixed_transport_cost > 0
                ):
                    continue

                if allocation[index] < minimum:

                    fitness -= (
                        minimum
                        - allocation[index]
                    ) * 20.0

        return fitness

    # ========================================================================
    # SELECTION
    # ========================================================================

    def _tournament_selection(
        self,
        population: List[List[float]],
        fitnesses: List[float],
    ) -> List[float]:

        tournament_size = min(
            4,
            len(population),
        )

        indices = self.random.sample(
            range(len(population)),
            tournament_size,
        )

        winner = max(
            indices,
            key=lambda index: fitnesses[index],
        )

        return copy.deepcopy(
            population[winner]
        )

    # ========================================================================
    # CROSSOVER
    # ========================================================================

    def _crossover(
        self,
        parent_a: List[float],
        parent_b: List[float],
    ) -> List[float]:

        if (
            self.random.random()
            > self.crossover_rate
        ):
            return copy.deepcopy(
                parent_a
            )

        child = []

        for index in range(
            len(self.CATEGORIES)
        ):

            alpha = self.random.random()

            value = (
                alpha * parent_a[index]
                + (1.0 - alpha)
                * parent_b[index]
            )

            child.append(
                value
            )

        return self._normalize_chromosome(
            child
        )

    # ========================================================================
    # MUTATION
    # ========================================================================

    def _mutate(
        self,
        chromosome: List[float],
    ) -> List[float]:

        chromosome = copy.deepcopy(
            chromosome
        )

        if (
            self.random.random()
            > self.mutation_rate
        ):
            return chromosome

        index = self.random.randrange(
            len(chromosome)
        )

        mutation = self.random.uniform(
            -0.15,
            0.15,
        )

        chromosome[index] = max(
            0.01,
            chromosome[index]
            + mutation,
        )

        return self._normalize_chromosome(
            chromosome
        )

    # ========================================================================
    # OPTIMIZATION
    # ========================================================================

    def optimize(
        self,
        itinerary: Any,
        user_budget: float,
        travelers: int = 1,
        rooms: int = 1,
        accommodation_cost_per_night: Optional[float] = None,
        transport_cost_per_day: Optional[float] = None,
        food_cost_per_person_per_day: Optional[float] = None,
        miscellaneous_cost_per_person_per_day: Optional[float] = None,
        accommodation_result: Optional[Dict[str, Any]] = None,
        transportation_result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Optimize itinerary budget.

        Returns the original itinerary plus budget metadata.

        Backward compatible:
            accommodation_result is optional.

        When supplied:
            the actual selected accommodation cost is fixed and the
            existing GA optimizes the remaining budget allocation.
        """

        user_budget = max(
            0.0,
            safe_float(
                user_budget,
                0.0,
            ),
        )

        if user_budget <= 0:

            return {
                "optimized": False,
                "reason": "User budget must be greater than zero.",
                "itinerary": copy.deepcopy(
                    itinerary
                ),
            }

        days = self._get_days(
            itinerary
        )

        if not days:

            return {
                "optimized": False,
                "reason": "No itinerary days found.",
                "itinerary": copy.deepcopy(
                    itinerary
                ),
            }

        # ------------------------------------------------------------
        # Accommodation result.
        # ------------------------------------------------------------

        accommodation_info = (
            self._extract_accommodation_result(
                accommodation_result
            )
        )

        fixed_accommodation_cost = (
            accommodation_info[
                "total_cost"
            ]
        )

        # ------------------------------------------------------------
        # If the real accommodation result supplies a room count,
        # use it instead of silently overriding it with the old
        # default room count.
        # ------------------------------------------------------------

        if (
            accommodation_result
            and accommodation_result.get(
                "rooms"
            ) is not None
        ):
            rooms = accommodation_info[
                "rooms"
            ]

        # ------------------------------------------------------------
        # Real transportation
        # ------------------------------------------------------------

        fixed_transport_cost = 0.0

        if transportation_result:

            transport_fare = safe_float(
                transportation_result.get(
                    "total_fare_npr",
                    0.0,
                ),
                0.0,
            )

            if transport_fare > 0:
                fixed_transport_cost = (
                    transport_fare * travelers
                )

        # ------------------------------------------------------------
        # Baseline.
        # ------------------------------------------------------------

        base_budget = (
            self.estimate_base_budget(
                itinerary=itinerary,
                travelers=travelers,
                rooms=rooms,
                accommodation_cost_per_night=(
                    accommodation_cost_per_night
                ),
                transport_cost_per_day=(
                    transport_cost_per_day
                ),
                food_cost_per_person_per_day=(
                    food_cost_per_person_per_day
                ),
                miscellaneous_cost_per_person_per_day=(
                    miscellaneous_cost_per_person_per_day
                ),
                accommodation_result=(
                    accommodation_result
                ),
                transportation_result=(
                    transportation_result
                ),
            )
        )

        fixed_costs = fixed_accommodation_cost + fixed_transport_cost
        if fixed_costs > user_budget:
            return {
                "optimized": False,
                "reason": (
                    f"Source-backed fixed costs ({fixed_costs:.2f} NPR) "
                    f"exceed the available budget ({user_budget:.2f} NPR)."
                ),
                "itinerary": copy.deepcopy(itinerary),
                "baseline_budget": base_budget,
            }

        # ------------------------------------------------------------
        # Population.
        # ------------------------------------------------------------

        population = (
            self._create_initial_population()
        )

        best_chromosome = copy.deepcopy(
            population[0]
        )

        best_fitness = self._fitness(
            best_chromosome,
            base_budget,
            user_budget,
            fixed_accommodation_cost=(
                fixed_accommodation_cost
            ),
            fixed_transport_cost=(
                fixed_transport_cost
            ),
        )

        history = []

        # ------------------------------------------------------------
        # Evolution.
        # ------------------------------------------------------------

        for generation in range(
            self.generations
        ):

            fitnesses = [
                self._fitness(
                    chromosome,
                    base_budget,
                    user_budget,
                    fixed_accommodation_cost=(
                        fixed_accommodation_cost
                    ),
                    fixed_transport_cost=(
                        fixed_transport_cost
                    ),
                )
                for chromosome in population
            ]

            generation_best_index = max(
                range(len(population)),
                key=lambda index: fitnesses[index],
            )

            generation_best_fitness = (
                fitnesses[
                    generation_best_index
                ]
            )

            if (
                generation_best_fitness
                > best_fitness
            ):

                best_fitness = (
                    generation_best_fitness
                )

                best_chromosome = copy.deepcopy(
                    population[
                        generation_best_index
                    ]
                )

            history.append(
                generation_best_fitness
            )

            ranked_indices = sorted(
                range(len(population)),
                key=lambda index: fitnesses[index],
                reverse=True,
            )

            next_population = [
                copy.deepcopy(
                    population[index]
                )
                for index in ranked_indices[
                    :self.elite_size
                ]
            ]

            while len(next_population) < (
                self.population_size
            ):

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

                child = self._crossover(
                    parent_a,
                    parent_b,
                )

                child = self._mutate(
                    child
                )

                next_population.append(
                    child
                )

            population = next_population

        # ------------------------------------------------------------
        # Final allocation.
        # ------------------------------------------------------------

        allocation = (
            self._normalize_chromosome(
                best_chromosome
            )
        )

        # The chromosome is a proposed distribution, not evidence that
        # optional costs will be incurred. Keep allocations bounded by
        # the estimates and source-backed prices in the baseline.
        optimized_budget = {
            category: max(0.0, safe_float(base_budget.get(category), 0.0))
            for category in self.CATEGORIES
        }

        if sum(optimized_budget.values()) > user_budget:
            fixed_categories = set()
            if fixed_accommodation_cost > 0:
                fixed_categories.add("accommodation")
            if fixed_transport_cost > 0:
                fixed_categories.add("transport")
            flexible = [
                name for name in self.CATEGORIES
                if name not in fixed_categories
            ]
            flexible_total = sum(optimized_budget[name] for name in flexible)
            available = max(0.0, user_budget - fixed_costs)
            scale = available / flexible_total if flexible_total else 0.0
            for name in flexible:
                optimized_budget[name] *= scale

        # ------------------------------------------------------------
        # IMPORTANT:
        # Real accommodation is a fixed actual cost.
        #
        # We preserve the old five-category chromosome, but do not
        # allow the GA to change the price of the selected hotel.
        # ------------------------------------------------------------

        if fixed_accommodation_cost > 0:

            optimized_budget[
                "accommodation"
            ] = fixed_accommodation_cost

        if fixed_transport_cost > 0:

            optimized_budget[
                "transport"
            ] = fixed_transport_cost

        optimized_total = sum(
            optimized_budget.values()
        )

        optimized_budget[
            "total"
        ] = optimized_total

        remaining_budget = (
            user_budget
            - optimized_total
        )

        # Avoid tiny floating-point negative values.
        if abs(remaining_budget) < 0.005:
            remaining_budget = 0.0

        food_price_source = (
            "data/processed/food.csv average_cost_npr"
            if not self.food_df.empty
            and "average_cost_npr" in self.food_df.columns
            else "configured food-cost default"
        )
        budget_semantics = {
            "baseline": "estimated_cost",
            "optimized": "estimate_bounded_budget_allocation",
            "optimized_is_actual_spending": False,
        }
        price_sources = {
            "accommodation": (
                accommodation_info["price_source"]
                if fixed_accommodation_cost > 0
                else None
            ),
            "transport": (
                transportation_result.get("source_type", "dotm_official_fare")
                if fixed_transport_cost > 0
                else None
            ),
            "food_estimate": food_price_source,
            "attraction_fees": (
                "No source-backed attraction price fields were available; "
                "fees are unknown and excluded from the estimate."
                if base_budget["attractions"] == 0
                else "Selected activity price fields in the recommendation data"
            ),
            "miscellaneous_estimate": (
                "Configured default rate, not a quoted market price"
            ),
        }
        price_sources["attraction_fee_status"] = base_budget[
            "attractions_cost_status"
        ]
        price_sources["unpriced_attraction_ids"] = base_budget[
            "unpriced_attraction_ids"
        ]

        # ------------------------------------------------------------
        # Result.
        # ------------------------------------------------------------

        result_itinerary = copy.deepcopy(
            itinerary
        )

        result_itinerary[
            "budget_optimization"
        ] = {
            "algorithm": "Genetic Algorithm",
            "population_size": self.population_size,
            "generations": self.generations,
            "mutation_rate": self.mutation_rate,
            "crossover_rate": self.crossover_rate,
            "random_seed": 42,

            "travelers": travelers,
            "rooms": rooms,

            "user_budget_npr": round(
                user_budget,
                2,
            ),

            "baseline_budget": {
                key: round(
                    value,
                    2,
                )
                for key, value in (
                    base_budget.items()
                )
                if isinstance(value, (int, float))
            },

            "optimized_budget": {
                key: round(
                    value,
                    2,
                )
                for key, value in (
                    optimized_budget.items()
                )
            },

            "remaining_budget_npr": round(
                remaining_budget,
                2,
            ),

            "fitness": round(
                best_fitness,
                4,
            ),

            "generations_completed": (
                self.generations
            ),

            "allocation_percentages": {
                category: round(
                    (
                        optimized_budget[
                            category
                        ]
                        / max(
                            1.0,
                            optimized_total,
                        )
                    )
                    * 100.0,
                    2,
                )
                for category in self.CATEGORIES
            },

            "budget_semantics": budget_semantics,
            "price_sources": price_sources,

            "history": [
                round(
                    value,
                    4,
                )
                for value in history
            ],
        }

        # ------------------------------------------------------------
        # Real accommodation metadata.
        # ------------------------------------------------------------

        if accommodation_result:

            result_itinerary[
                "budget_optimization"
            ][
                "accommodation"
            ] = {
                "hotel_name": accommodation_info[
                    "hotel_name"
                ],
                "room_name": accommodation_info[
                    "room_name"
                ],
                "capacity": accommodation_info[
                    "capacity"
                ],
                "rooms": accommodation_info[
                    "rooms"
                ],
                "price_per_night_npr": round(
                    accommodation_info[
                        "price_per_night"
                    ],
                    2,
                ),
                "nights": accommodation_info[
                    "nights"
                ],
                "total_cost_npr": round(
                    accommodation_info[
                        "total_cost"
                    ],
                    2,
                ),
                "price_source": accommodation_info[
                    "price_source"
                ],
            }

        # ------------------------------------------------------------
        # Real transportation metadata.
        # ------------------------------------------------------------

        if transportation_result:

            result_itinerary[
                "budget_optimization"
            ][
                "transportation"
            ] = {
                "transport_type": transportation_result.get(
                    "transport_type",
                    "bus",
                ),
                "source_type": transportation_result.get(
                    "source_type",
                    "dotm_official_fare",
                ),
                "fare_type": transportation_result.get(
                    "fare_type",
                    "normal",
                ),
                "origin": transportation_result.get(
                    "origin"
                ),
                "destination": transportation_result.get(
                    "destination"
                ),
                "distance_km": round(
                    safe_float(
                        transportation_result.get(
                            "total_distance_km",
                            0.0,
                        ),
                        0.0,
                    ),
                    2,
                ),
                "fare_per_person_npr": round(
                    safe_float(
                        transportation_result.get(
                            "total_fare_npr",
                            0.0,
                        ),
                        0.0,
                    ),
                    2,
                ),
                "travelers": travelers,
                "total_cost_npr": round(
                    fixed_transport_cost,
                    2,
                ),
            }

        return {
            "optimized": True,
            "itinerary": result_itinerary,
            "baseline_budget": base_budget,
            "optimized_budget": optimized_budget,
            "remaining_budget": remaining_budget,
            "fitness": best_fitness,
            "budget_semantics": budget_semantics,
            "price_sources": price_sources,
        }

    # ========================================================================
    # REPORT
    # ========================================================================

    def print_result(
        self,
        result: Dict[str, Any],
    ) -> None:
        """Print budget optimization result."""

        print()
        print("=" * 80)
        print("BUDGET GA - OPTIMIZATION RESULT")
        print("=" * 80)

        if not result.get(
            "optimized",
            False,
        ):

            print(
                "Optimization failed:"
            )

            print(
                result.get(
                    "reason",
                    "Unknown error.",
                )
            )

            return

        baseline = result[
            "baseline_budget"
        ]

        optimized = result[
            "optimized_budget"
        ]

        remaining = result[
            "remaining_budget"
        ]

        print()
        print(
            "BASELINE BUDGET"
        )

        print("-" * 80)

        for category in self.CATEGORIES:

            print(
                f"{category.title():<20}: "
                f"NPR {baseline[category]:,.2f}"
            )

        print(
            f"{'Total':<20}: "
            f"NPR {baseline['total']:,.2f}"
        )

        # ------------------------------------------------------------
        # Real accommodation.
        # ------------------------------------------------------------

        budget_optimization = result[
            "itinerary"
        ].get(
            "budget_optimization",
            {}
        )

        accommodation = (
            budget_optimization.get(
                "accommodation"
            )
        )

        if accommodation:

            print()
            print(
                "REAL ACCOMMODATION"
            )

            print("-" * 80)

            print(
                f"{'Hotel':<20}: "
                f"{accommodation.get('hotel_name') or 'Unknown'}"
            )

            print(
                f"{'Room':<20}: "
                f"{accommodation.get('room_name') or 'Unknown'}"
            )

            capacity = accommodation.get(
                "capacity"
            )

            print(
                f"{'Capacity':<20}: "
                f"{capacity if capacity else 'Unknown'}"
            )

            print(
                f"{'Rooms':<20}: "
                f"{accommodation.get('rooms', 1)}"
            )

            print(
                f"{'Price/night':<20}: "
                f"NPR {accommodation.get('price_per_night_npr', 0.0):,.2f}"
            )

            print(
                f"{'Nights':<20}: "
                f"{accommodation.get('nights', 0)}"
            )

            print(
                f"{'Accommodation':<20}: "
                f"NPR {accommodation.get('total_cost_npr', 0.0):,.2f}"
            )

            print(
                f"{'Price source':<20}: "
                f"{accommodation.get('price_source') or 'Unknown'}"
            )

        print()
        print(
            "GA OPTIMIZED BUDGET"
        )

        print("-" * 80)

        for category in self.CATEGORIES:

            print(
                f"{category.title():<20}: "
                f"NPR {optimized[category]:,.2f}"
            )

        print(
            f"{'Total':<20}: "
            f"NPR {optimized['total']:,.2f}"
        )

        print()
        print(
            f"User budget        : "
            f"NPR {result['itinerary']['budget_optimization']['user_budget_npr']:,.2f}"
        )

        print(
            f"Remaining budget   : "
            f"NPR {remaining:,.2f}"
        )

        print(
            f"Budget usage       : "
            f"{(
                optimized['total']
                / max(
                    1.0,
                    result[
                        'itinerary'
                    ][
                        'budget_optimization'
                    ][
                        'user_budget_npr'
                    ],
                )
                * 100.0
            ):,.2f}%"
        )

        print(
            f"Within budget      : "
            f"{optimized['total'] <= result['itinerary']['budget_optimization']['user_budget_npr'] + 0.01}"
        )

        print(
            f"GA fitness         : "
            f"{result['fitness']:.4f}"
        )

        print()
        print(
            "ALLOCATION"
        )

        print("-" * 80)

        percentages = result[
            "itinerary"
        ][
            "budget_optimization"
        ][
            "allocation_percentages"
        ]

        for category in self.CATEGORIES:

            print(
                f"{category.title():<20}: "
                f"{percentages[category]:.2f}%"
            )


# ============================================================================
# TEST
# ============================================================================
if __name__ == "__main__":

    print()
    print("=" * 100)
    print("SMARTTRIP AI - BUDGET GA VALIDATION SUITE")
    print("=" * 100)

    # ------------------------------------------------------------------------
    # Imports
    # ------------------------------------------------------------------------

    from models.recommendation.recommendation_ranker import (
        RecommendationRanker,
    )

    from models.optimization.greedy_scheduler import (
        GreedyScheduler,
    )

    from models.optimization.itinerary_ga import (
        ItineraryGA,
    )

    from services.accommodation_service import (
        AccommodationService,
    )

    from services.transportation_service import (
        TransportationService,
    )

    # ------------------------------------------------------------------------
    # Common travel configuration
    # ------------------------------------------------------------------------

    test_interests = [
        "culture",
        "heritage",
    ]

    origin = "Kakadbhitta"

    destination = "Pokhara"

    season = "autumn"

    user_latitude = 27.6667
    user_longitude = 85.3333

    max_distance_km = 50

    preferred_duration_hours = 2.0

    top_k = 20

    hotel_max_price_per_night = 6000.0

    # ------------------------------------------------------------------------
    # Validation test cases
    # ------------------------------------------------------------------------

    TEST_CASES = [
        {
            "name": "1 traveler - 2 days",
            "travelers": 1,
            "days": 2,
            "budget": 30000.0,
        },
        {
            "name": "2 travelers - 2 days",
            "travelers": 2,
            "days": 2,
            "budget": 30000.0,
        },
        {
            "name": "4 travelers - 2 days",
            "travelers": 4,
            "days": 2,
            "budget": 30000.0,
        },
        {
            "name": "2 travelers - 3 days",
            "travelers": 2,
            "days": 3,
            "budget": 30000.0,
        },
        {
            "name": "2 travelers - 5 days",
            "travelers": 2,
            "days": 5,
            "budget": 30000.0,
        },
        {
            "name": "Tight budget",
            "travelers": 2,
            "days": 2,
            "budget": 10000.0,
        },
    ]

    # ------------------------------------------------------------------------
    # Create shared services
    # ------------------------------------------------------------------------

    print()
    print("Initializing SmartTrip components...")

    ranker = RecommendationRanker()

    scheduler = GreedyScheduler()

    itinerary_ga = ItineraryGA(
        population_size=40,
        generations=80,
        mutation_rate=0.15,
        crossover_rate=0.85,
        elite_size=4,
        random_seed=42,
    )

    accommodation_service = AccommodationService()

    transportation_service = TransportationService(
        beam_width=5,
        max_legs=4,
        fare_type="normal",
        fare_weight=0.6,
        distance_weight=0.4,
    )

    # ------------------------------------------------------------------------
    # Validation results
    # ------------------------------------------------------------------------

    validation_results = []

    # ------------------------------------------------------------------------
    # Run every test case
    # ------------------------------------------------------------------------

    for test_number, test_case in enumerate(
        TEST_CASES,
        start=1,
    ):

        test_name = test_case["name"]
        travelers = test_case["travelers"]
        number_of_days = test_case["days"]
        user_budget = test_case["budget"]

        print()
        print("=" * 100)
        print(
            f"TEST {test_number}/{len(TEST_CASES)}: "
            f"{test_name}"
        )
        print("=" * 100)

        try:

            # ---------------------------------------------------------------
            # Nights
            # ---------------------------------------------------------------

            nights = max(
                1,
                number_of_days - 1,
            )

            print()
            print("INPUT")
            print("-" * 80)
            print(
                f"Travelers          : {travelers}"
            )
            print(
                f"Trip days          : {number_of_days}"
            )
            print(
                f"Expected nights    : {nights}"
            )
            print(
                f"User budget        : NPR {user_budget:,.2f}"
            )

            # ---------------------------------------------------------------
            # Recommendation
            # ---------------------------------------------------------------

            ranked = ranker.rank(
                interests=test_interests,
                destination=destination,
                season=season,
                user_latitude=user_latitude,
                user_longitude=user_longitude,
                max_distance_km=max_distance_km,
                preferred_duration_hours=preferred_duration_hours,
                top_k=top_k,
            )

            print()
            print(
                f"Recommendations    : {len(ranked)}"
            )

            if not ranked:

                raise RuntimeError(
                    "No recommendations returned."
                )

            # ---------------------------------------------------------------
            # Greedy itinerary
            # ---------------------------------------------------------------

            itinerary = scheduler.schedule(
                ranked_attractions=ranked,
                number_of_days=number_of_days,
                start_latitude=user_latitude,
                start_longitude=user_longitude,
            )

            # ---------------------------------------------------------------
            # Itinerary GA
            # ---------------------------------------------------------------

            itinerary_result = (
                itinerary_ga.optimize(
                    itinerary=itinerary,
                    requested_interests=test_interests,
                )
            )

            if not itinerary_result.get(
                "optimized",
                False,
            ):

                raise RuntimeError(
                    "Itinerary GA failed: "
                    + str(
                        itinerary_result.get(
                            "reason",
                            "Unknown reason",
                        )
                    )
                )

            optimized_itinerary = (
                itinerary_result[
                    "itinerary"
                ]
            )

            # ---------------------------------------------------------------
            # Real accommodation
            # ---------------------------------------------------------------

            accommodation_results = (
                accommodation_service.recommend(
                    destination=destination,
                    latitude=user_latitude,
                    longitude=user_longitude,
                    travelers=travelers,
                    nights=nights,
                    max_price_npr=hotel_max_price_per_night,
                    top_k=1,
                    max_distance_km=max_distance_km,
                )
            )

            if not accommodation_results:

                raise RuntimeError(
                    "No suitable accommodation found."
                )

            accommodation_result = (
                accommodation_results[0]
            )

            # ---------------------------------------------------------------
            # Extract accommodation fields
            # ---------------------------------------------------------------

            hotel_name = (
                accommodation_result.get(
                    "hotel_name",
                    "Unknown",
                )
            )

            room_name = (
                accommodation_result.get(
                    "room_name",
                    "Unknown",
                )
            )

            capacity = safe_float(
                accommodation_result.get(
                    "capacity_per_room",
                    accommodation_result.get(
                        "capacity",
                        0,
                    ),
                ),
                0.0,
            )

            actual_rooms = int(
                safe_float(
                    accommodation_result.get(
                        "rooms",
                        1,
                    ),
                    1.0,
                )
            )

            price_per_night = safe_float(
                accommodation_result.get(
                    "price_per_night_npr",
                    accommodation_result.get(
                        "nightly_cost_npr",
                        0.0,
                    ),
                ),
                0.0,
            )

            actual_accommodation = safe_float(
                accommodation_result.get(
                    "total_cost_npr",
                    accommodation_result.get(
                        "total_cost",
                        accommodation_result.get(
                            "total",
                            0.0,
                        ),
                    ),
                ),
                0.0,
            )

            price_source = (
                accommodation_result.get(
                    "price_source",
                    "Unknown",
                )
            )

            # ---------------------------------------------------------------
            # Expected room calculation
            # ---------------------------------------------------------------

            if capacity > 0:

                expected_rooms = int(
                    math.ceil(
                        travelers / capacity
                    )
                )

            else:

                expected_rooms = actual_rooms

            # ---------------------------------------------------------------
            # Expected accommodation calculation
            # ---------------------------------------------------------------

            expected_accommodation = (
                price_per_night
                * actual_rooms
                * nights
            )

            accommodation_calculation_ok = (
                abs(
                    actual_accommodation
                    - expected_accommodation
                )
                < 0.01
            )

            room_calculation_ok = (
                capacity <= 0
                or actual_rooms >= expected_rooms
            )

            nights_ok = (
                accommodation_result.get(
                    "nights",
                    nights,
                )
                == nights
            )

            # ---------------------------------------------------------------
            # Print accommodation result
            # ---------------------------------------------------------------

            print()
            print("REAL ACCOMMODATION")
            print("-" * 80)

            print(
                f"Hotel              : {hotel_name}"
            )

            print(
                f"Room               : {room_name}"
            )

            print(
                f"Capacity/room      : "
                f"{int(capacity) if capacity.is_integer() else capacity}"
            )

            print(
                f"Travelers          : {travelers}"
            )

            print(
                f"Rooms              : {actual_rooms}"
            )

            print(
                f"Expected rooms     : {expected_rooms}"
            )

            print(
                f"Nights             : {nights}"
            )

            print(
                f"Price/night        : "
                f"NPR {price_per_night:,.2f}"
            )

            print(
                f"Expected total     : "
                f"NPR {expected_accommodation:,.2f}"
            )

            print(
                f"Actual total       : "
                f"NPR {actual_accommodation:,.2f}"
            )

            print(
                f"Price source       : {price_source}"
            )

            # ---------------------------------------------------------------
            # Real transportation
            # ---------------------------------------------------------------

            transportation_result = (
                transportation_service.best(
                    origin=origin,
                    destination=destination,
                )
            )

            if not transportation_result:
                raise RuntimeError(
                    "No official DoTM transportation route found "
                    f"for {origin} -> {destination}."
                )

            transport_fare_per_person = safe_float(
                transportation_result.get(
                    "total_fare_npr",
                    0.0,
                ),
                0.0,
            )

            transport_total = (
                transport_fare_per_person
                * travelers
            )

            print()
            print("REAL TRANSPORTATION")
            print("-" * 80)
            print(
                f"Origin             : "
                f"{transportation_result.get('origin')}"
            )
            print(
                f"Destination        : "
                f"{transportation_result.get('destination')}"
            )
            print(
                f"Distance           : "
                f"{safe_float(transportation_result.get('total_distance_km'), 0.0):,.1f} km"
            )
            print(
                f"Fare/person        : "
                f"NPR {transport_fare_per_person:,.2f}"
            )
            print(
                f"Travelers          : {travelers}"
            )
            print(
                f"Expected total     : "
                f"NPR {transport_total:,.2f}"
            )
            print(
                f"Source             : "
                f"{transportation_result.get('source_type')}"
            )

            # ---------------------------------------------------------------
            # Budget GA
            # ---------------------------------------------------------------

            budget_ga = BudgetGA(
                population_size=40,
                generations=80,
                mutation_rate=0.15,
                crossover_rate=0.85,
                elite_size=4,
                random_seed=42,
            )

            budget_result = budget_ga.optimize(
                itinerary=optimized_itinerary,
                user_budget=user_budget,
                travelers=travelers,
                rooms=actual_rooms,
                accommodation_result=(
                    accommodation_result
                ),
                transportation_result=(
                    transportation_result
                ),
            )

            # ---------------------------------------------------------------
            # Extract optimized budget
            # ---------------------------------------------------------------

            optimized_budget = (
                budget_result.get(
                    "optimized_budget",
                    {},
                )
            )

            optimized_accommodation = safe_float(
                optimized_budget.get(
                    "accommodation",
                    0.0,
                ),
                0.0,
            )

            optimized_total = safe_float(
                optimized_budget.get(
                    "total",
                    0.0,
                ),
                0.0,
            )

            remaining_budget = safe_float(
                budget_result.get(
                    "remaining_budget",
                    user_budget - optimized_total,
                ),
                0.0,
            )

            within_budget = (
                optimized_total
                <= user_budget + 0.01
            )

            accommodation_fixed = (
                abs(
                    optimized_accommodation
                    - actual_accommodation
                )
                < 0.01
            )

            optimized_transport = safe_float(
                optimized_budget.get(
                    "transport",
                    0.0,
                ),
                0.0,
            )

            transportation_fixed = (
                abs(
                    optimized_transport
                    - transport_total
                )
                < 0.01
            )

            # ---------------------------------------------------------------
            # Final test checks
            # ---------------------------------------------------------------

            checks = {
                "recommendations": len(ranked) > 0,
                "itinerary_ga": itinerary_result.get(
                    "optimized",
                    False,
                ),
                "room_calculation": room_calculation_ok,
                "nights_calculation": nights_ok,
                "accommodation_math": accommodation_calculation_ok,
                "accommodation_fixed": accommodation_fixed,
                "transportation_fixed": transportation_fixed,
                "within_budget": within_budget,
            }

            test_passed = all(
                checks.values()
            )

            # ---------------------------------------------------------------
            # Print GA result
            # ---------------------------------------------------------------

            print()
            print("BUDGET GA RESULT")
            print("-" * 80)

            print(
                f"Accommodation      : "
                f"NPR {optimized_accommodation:,.2f}"
            )

            print(
                f"Food               : "
                f"NPR {safe_float(
                    optimized_budget.get(
                        'food',
                        0.0,
                    ),
                    0.0,
                ):,.2f}"
            )

            print(
                f"Transport          : "
                f"NPR {safe_float(
                    optimized_budget.get(
                        'transport',
                        0.0,
                    ),
                    0.0,
                ):,.2f}"
            )

            print(
                f"Attractions        : "
                f"NPR {safe_float(
                    optimized_budget.get(
                        'attractions',
                        0.0,
                    ),
                    0.0,
                ):,.2f}"
            )

            print(
                f"Miscellaneous      : "
                f"NPR {safe_float(
                    optimized_budget.get(
                        'miscellaneous',
                        0.0,
                    ),
                    0.0,
                ):,.2f}"
            )

            print(
                f"Total              : "
                f"NPR {optimized_total:,.2f}"
            )

            print(
                f"User budget        : "
                f"NPR {user_budget:,.2f}"
            )

            print(
                f"Remaining          : "
                f"NPR {remaining_budget:,.2f}"
            )

            print(
                f"Within budget      : "
                f"{within_budget}"
            )

            # ---------------------------------------------------------------
            # Print checks
            # ---------------------------------------------------------------

            print()
            print("VALIDATION CHECKS")
            print("-" * 80)

            for check_name, passed in checks.items():

                status = (
                    "PASS"
                    if passed
                    else "FAIL"
                )

                print(
                    f"{check_name:<25}: "
                    f"{status}"
                )

            # ---------------------------------------------------------------
            # Save result
            # ---------------------------------------------------------------

            validation_results.append(
                {
                    "test": test_name,
                    "travelers": travelers,
                    "days": number_of_days,
                    "nights": nights,
                    "hotel": hotel_name,
                    "room": room_name,
                    "capacity": capacity,
                    "rooms": actual_rooms,
                    "price_per_night": price_per_night,
                    "accommodation": actual_accommodation,
                    "transportation": transport_total,
                    "budget": user_budget,
                    "optimized_total": optimized_total,
                    "remaining": remaining_budget,
                    "passed": test_passed,
                }
            )

            print()
            print(
                "TEST STATUS       : "
                + (
                    "PASS"
                    if test_passed
                    else "FAIL"
                )
            )

        except Exception as exc:

            print()
            print(
                "TEST STATUS       : FAIL"
            )

            print(
                f"ERROR             : {exc}"
            )

            validation_results.append(
                {
                    "test": test_name,
                    "travelers": travelers,
                    "days": number_of_days,
                    "nights": max(
                        1,
                        number_of_days - 1,
                    ),
                    "hotel": "ERROR",
                    "room": "ERROR",
                    "capacity": 0,
                    "rooms": 0,
                    "price_per_night": 0,
                    "accommodation": 0,
                    "budget": user_budget,
                    "optimized_total": 0,
                    "remaining": 0,
                    "passed": False,
                }
            )

    # =========================================================================
    # FINAL VALIDATION SUMMARY
    # =========================================================================

    print()
    print()
    print("=" * 100)
    print("BUDGET GA VALIDATION SUMMARY")
    print("=" * 100)

    print()

    print(
        f"{'TEST':<30}"
        f"{'TRAVELERS':>10}"
        f"{'DAYS':>8}"
        f"{'NIGHTS':>9}"
        f"{'ROOMS':>8}"
        f"{'ACCOMMODATION':>18}"
        f"{'TRANSPORT':>16}"
        f"{'TOTAL':>16}"
        f"{'STATUS':>10}"
    )

    print("-" * 100)

    passed_count = 0
    failed_count = 0

    for result in validation_results:

        if result["passed"]:
            passed_count += 1
            status = "PASS"
        else:
            failed_count += 1
            status = "FAIL"

        print(
            f"{result['test']:<30}"
            f"{result['travelers']:>10}"
            f"{result['days']:>8}"
            f"{result['nights']:>9}"
            f"{result['rooms']:>8}"
            f"{result['accommodation']:>18,.2f}"
            f"{result.get('transportation', 0.0):>16,.2f}"
            f"{result['optimized_total']:>16,.2f}"
            f"{status:>10}"
        )

    print("-" * 100)

    print()
    print(
        f"Passed tests : {passed_count}"
    )

    print(
        f"Failed tests : {failed_count}"
    )

    print(
        f"Total tests  : {len(validation_results)}"
    )

    print()

    if failed_count == 0:

        print(
            "RESULT: ALL BUDGET GA VALIDATION TESTS PASSED"
        )

    else:

        print(
            "RESULT: SOME BUDGET GA VALIDATION TESTS FAILED"
        )

    print()
    print("=" * 100)
