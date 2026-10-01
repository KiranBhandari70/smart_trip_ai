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
    ) -> float:
        """
        Extract attraction/activity cost.

        If the itinerary does not contain a cost field, zero is returned.
        """

        if not isinstance(
            item,
            dict,
        ):
            return 0.0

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

        return DEFAULT_MIN_ATTRACTION_COST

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
    ) -> Dict[str, float]:
        """
        Estimate the initial trip budget.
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

        # Accommodation.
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

        # Food.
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

        # Transport.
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

        # Attractions.
        attractions = 0.0

        for day in days:

            for item in self._get_day_items(day):

                attractions += (
                    self._get_attraction_cost(
                        item
                    )
                    * travelers
                )

        # Miscellaneous.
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
    ) -> float:
        """
        Evaluate a budget allocation.

        Higher is better.

        The objective rewards:

            - Staying within budget
            - Reasonable allocation
            - Low unnecessary spending
            - Alignment with baseline cost structure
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

            # Reward reasonable remaining budget,
            # but don't reward huge unused amounts.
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

            difference = sum(
                abs(
                    allocation[index]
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
    ) -> Dict[str, Any]:
        """
        Optimize itinerary budget.

        Returns the original itinerary plus budget metadata.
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
            )
        )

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

        optimized_budget = {
            category: (
                allocation[index]
                * base_budget["total"]
            )
            for index, category in enumerate(
                self.CATEGORIES
            )
        }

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
                    allocation[index]
                    * 100.0,
                    2,
                )
                for index, category in enumerate(
                    self.CATEGORIES
                )
            },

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
            "itinerary": result_itinerary,
            "baseline_budget": base_budget,
            "optimized_budget": optimized_budget,
            "remaining_budget": remaining_budget,
            "fitness": best_fitness,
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
    print("=" * 80)
    print("SMARTTRIP AI - BUDGET GENETIC ALGORITHM")
    print("=" * 80)

    # ------------------------------------------------------------------------
    # Existing components.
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

    # ------------------------------------------------------------------------
    # Same test scenario.
    # ------------------------------------------------------------------------

    test_interests = [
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

    # ------------------------------------------------------------------------
    # Budget test values.
    # ------------------------------------------------------------------------

    travelers = 2

    rooms = 1

    user_budget = 30000.0

    # ------------------------------------------------------------------------
    # Recommendation.
    # ------------------------------------------------------------------------

    print()
    print(
        "Generating recommendations..."
    )

    ranker = RecommendationRanker()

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

    print(
        f"Candidates received: "
        f"{len(ranked)}"
    )

    # ------------------------------------------------------------------------
    # Greedy schedule.
    # ------------------------------------------------------------------------

    scheduler = GreedyScheduler()

    itinerary = scheduler.schedule(
        ranked_attractions=ranked,
        number_of_days=number_of_days,
        start_latitude=user_latitude,
        start_longitude=user_longitude,
    )

    # ------------------------------------------------------------------------
    # Itinerary GA.
    # ------------------------------------------------------------------------

    print()
    print(
        "Optimizing itinerary..."
    )

    itinerary_ga = ItineraryGA(
        population_size=40,
        generations=80,
        mutation_rate=0.15,
        crossover_rate=0.85,
        elite_size=4,
        random_seed=42,
    )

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

        print(
            "Itinerary GA failed:"
        )

        print(
            itinerary_result.get(
                "reason"
            )
        )

        sys.exit(1)

    optimized_itinerary = (
        itinerary_result[
            "itinerary"
        ]
    )

    # ------------------------------------------------------------------------
    # Budget GA.
    # ------------------------------------------------------------------------

    print()
    print(
        "Running budget genetic algorithm..."
    )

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
        rooms=rooms,
    )

    # ------------------------------------------------------------------------
    # Result.
    # ------------------------------------------------------------------------

    budget_ga.print_result(
        budget_result
    )

    print()
    print("=" * 80)
    print("BUDGET GA COMPLETE")
    print("=" * 80)