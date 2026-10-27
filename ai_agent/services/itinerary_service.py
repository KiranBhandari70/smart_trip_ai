import math
from typing import Optional

from services.transportation_service import TransportationService
from services.budget_service import BudgetService
from models.recommendation.recommendation_ranker import RecommendationRanker
from models.optimization.greedy_scheduler import GreedyScheduler
from models.optimization.itinerary_ga import ItineraryGA
from typing import Any, Dict, List, Optional
from services.accommodation_service import AccommodationService
from models.optimization.budget_ga import BudgetGA
from services.destination_scope import validate_trained_destination


MAX_ATTRACTIONS_PER_DAY = 6
INTEREST_NEIGHBORS = {
    "food": ["culture", "heritage", "shopping"],
    "culture": ["heritage", "religious", "food", "history"],
    "heritage": ["culture", "history", "religious"],
    "history": ["heritage", "culture", "religious"],
    "nature": ["scenic", "hiking", "wildlife"],
    "adventure": ["hiking", "nature", "scenic"],
    "hiking": ["nature", "scenic", "adventure"],
    "wildlife": ["nature", "scenic", "hiking"],
    "religious": ["heritage", "culture", "history"],
    "scenic": ["nature", "hiking", "culture"],
    "relaxation": ["wellness", "nature", "scenic"],
}


def _interest_search_profiles(interests: list[str]) -> list[list[str]]:
    requested = list(dict.fromkeys(str(value).strip().lower() for value in interests if str(value).strip()))
    expanded = list(requested)
    for interest in requested:
        expanded.extend(INTEREST_NEIGHBORS.get(interest, []))
    broad = list(dict.fromkeys(expanded + ["culture", "nature", "heritage", "scenic"]))
    profiles = []
    for profile in (requested, list(dict.fromkeys(expanded)), broad):
        if profile and profile not in profiles:
            profiles.append(profile)
    return profiles


def _empty_day(day_number: int) -> dict:
    return {
        "day": day_number,
        "items": [],
        "total_attractions": 0,
        "total_distance_km": 0.0,
        "total_travel_time_hours": 0.0,
        "total_visit_time_hours": 0.0,
        "interests_covered": [],
    }


def _finite_float(value: Any, fallback: float) -> float:
    try:
        number = float(value)
        return number if math.isfinite(number) else float(fallback)
    except (TypeError, ValueError):
        return float(fallback)


def _complete_destination_candidates(
    ranker,
    ranked: list[dict],
    district_catalog,
    interests: list[str],
    latitude: float,
    longitude: float,
    top_k: int,
    max_distance_km: float,
) -> list[dict]:
    """Supplement KNN's limited retrieval with every trained district row."""
    candidates = [dict(item) for item in (ranked or [])]
    seen = {
        str(item.get("attraction_id") or item.get("id") or "").strip().lower()
        for item in candidates
    }
    feature_indexes = {
        str(row.get("attraction_id") or "").strip().lower(): index
        for index, (_, row) in enumerate(ranker.knn.attractions.iterrows())
    }
    preference = ranker.knn.build_preference_vector(interests)
    extras = []
    for _, row in district_catalog.iterrows():
        attraction_id = str(row.get("attraction_id") or "").strip()
        key = attraction_id.lower()
        if not attraction_id or key in seen:
            continue
        feature_index = feature_indexes.get(key)
        if feature_index is None:
            continue
        feature_vector = ranker.knn.X[feature_index]
        interest_match = ranker.knn.calculate_interest_match(feature_vector, preference)
        matched = [
            column.replace("interest_", "")
            for index, column in enumerate(ranker.knn.interest_columns)
            if preference[index] > 0 and feature_vector[index] > 0
        ]
        distance_score, distance_km = ranker.calculate_distance_score(
            row, latitude, longitude, max_distance_km,
        )
        duration_score = ranker.calculate_duration_score(row, 2.0)
        score = 0.65 * interest_match + 0.20 * distance_score + 0.15 * duration_score
        item = row.to_dict()
        item.update({
            "attraction_id": attraction_id,
            "score": round(score, 4),
            "final_score": round(score, 4),
            "recommendation_score": round(score, 4),
            "interest_match": round(interest_match, 4),
            "matched_interests": matched,
            "distance_km": distance_km,
        })
        extras.append(item)

    extras.sort(
        key=lambda item: (
            -float(item.get("interest_match") or 0.0),
            float(item.get("distance_km") or float("inf")),
            str(item.get("attraction_name") or ""),
        )
    )
    return (candidates + extras)[:top_k]


def _ensure_day_count(itinerary: Any, number_of_days: int) -> dict:
    """Keep a day-wise schedule aligned with the requested trip length."""
    if not isinstance(itinerary, dict):
        itinerary = {}
    days = itinerary.get("days") or itinerary.get("itinerary") or []
    if not isinstance(days, list):
        days = []
    normalized = [day if isinstance(day, dict) else {} for day in days]
    while len(normalized) < number_of_days:
        normalized.append(_empty_day(len(normalized) + 1))
    normalized = normalized[:number_of_days]
    for index, day in enumerate(normalized, start=1):
        day["day"] = index
        items = day.get("items")
        if not isinstance(items, list):
            activities = day.get("activities")
            day["items"] = activities if isinstance(activities, list) else []
        day["total_attractions"] = len(day["items"])
    itinerary["days"] = normalized
    itinerary["number_of_days"] = number_of_days
    itinerary["total_attractions"] = sum(
        len(day.get("items") or []) for day in normalized
    )
    return itinerary


def _attach_catalog_descriptions(days: list, recommendations: list) -> None:
    """Copy trained attraction descriptions onto scheduled stops when missing."""
    by_id = {
        str(item.get("attraction_id") or item.get("id") or "").strip().lower(): item
        for item in (recommendations or [])
        if isinstance(item, dict)
    }
    for day in days or []:
        for item in day.get("items") or []:
            if not isinstance(item, dict):
                continue
            if str(item.get("description") or "").strip():
                continue
            source = by_id.get(str(item.get("attraction_id") or "").strip().lower(), {})
            description = str(source.get("description") or "").strip()
            name = str(item.get("attraction_name") or item.get("name") or "this stop")
            category = str(item.get("category") or source.get("category") or "local experience")
            item["description"] = description or (
                f"{name} is a {category.lower()} from the trained destination catalog."
            )


class ItineraryService:
    """
    Main service responsible for constructing a Smart Trip itinerary.

    Transportation is obtained from the official DoTM fare dataset
    through TransportationService.
    """

    def __init__(
        self,
        transport_service: Optional[TransportationService] = None,
    ):
        self.transport_service = (
            transport_service or TransportationService()
        )

        # ------------------------------------------------------------------
    # ATTRACTIONS / ACTIVITIES
    # ------------------------------------------------------------------

    def generate_activity_itinerary(
        self,
        destination: str,
        interests: list[str],
        season: str,
        number_of_days: int,
        user_latitude: float,
        user_longitude: float,
        max_distance_km: float = 50.0,
        preferred_duration_hours: float = 2.0,
        top_k: int = 20,
    ):
        """
        Generate a destination-specific activity itinerary.

        Pipeline:
            RecommendationRanker
                ↓
            KNN + Clustering + Ranking
                ↓
            GreedyScheduler
                ↓
            ItineraryGA
        """

        if not destination:
            raise ValueError("Destination is required.")

        if number_of_days <= 0:
            raise ValueError("number_of_days must be greater than 0.")

        ranker = RecommendationRanker()
        destination_scope = validate_trained_destination(ranker, destination)
        district_id = str(destination_scope.get("district_id") or "").strip().lower()
        district_catalog = ranker.add_destination_metadata(ranker.knn.attractions.copy())
        district_catalog = district_catalog[
            district_catalog["district_id"].astype(str).str.strip().str.lower() == district_id
        ]

        capacity = max(1, number_of_days * MAX_ATTRACTIONS_PER_DAY)
        effective_top_k = min(max(int(top_k), min(capacity, 12)), capacity)
        search_radii = list(dict.fromkeys([
            max(1.0, float(max_distance_km)),
            max(100.0, float(max_distance_km)),
            max(200.0, float(max_distance_km)),
        ]))
        scheduler_profiles = [
            ("standard", GreedyScheduler(max_attractions_per_day=MAX_ATTRACTIONS_PER_DAY)),
            ("extended_day", GreedyScheduler(
                start_hour=8.0, end_hour=19.0, lunch_start=13.0, lunch_end=13.5,
                max_attractions_per_day=MAX_ATTRACTIONS_PER_DAY,
            )),
            ("long_day", GreedyScheduler(
                start_hour=7.0, end_hour=20.0, lunch_start=13.0, lunch_end=13.5,
                max_attractions_per_day=MAX_ATTRACTIONS_PER_DAY,
            )),
        ]
        best_schedule = None
        best_recommendations = []
        best_profile = list(interests)
        best_relaxation = {"search_radius_km": max_distance_km, "schedule": "standard"}
        last_error: Optional[Exception] = None

        interest_profiles = _interest_search_profiles(interests)
        # The user's wording may not match one of the dataset's canonical
        # labels.  A final catalog-wide interest query keeps destination
        # results available even when the requested tags have no matches.
        dataset_interests = [
            str(column).replace("interest_", "").strip().lower()
            for column in getattr(ranker.knn, "interest_columns", [])
            if str(column).strip()
        ]
        if dataset_interests and dataset_interests not in interest_profiles:
            interest_profiles.append(dataset_interests)
        for profile_index, interest_profile in enumerate(interest_profiles):
            for radius_index, search_radius in enumerate(search_radii):
                model_ranked = ranker.rank(
                    interests=interest_profile,
                    destination=destination,
                    season=season,
                    user_latitude=user_latitude,
                    user_longitude=user_longitude,
                    max_distance_km=search_radius,
                    preferred_duration_hours=preferred_duration_hours,
                    top_k=effective_top_k,
                )
                ranked = _complete_destination_candidates(
                    ranker,
                    model_ranked,
                    district_catalog,
                    interest_profile,
                    user_latitude,
                    user_longitude,
                    effective_top_k,
                    search_radius,
                )
                dataset_supplement_used = len(ranked) > len(model_ranked or [])
                if not ranked:
                    continue

                for schedule_index, (schedule_name, scheduler) in enumerate(scheduler_profiles):
                    scheduled_choice = None
                    selected_choice = None
                    for size in range(len(ranked), 0, -1):
                        selected = ranked[:size]
                        try:
                            scheduled = scheduler.schedule(
                                ranked_attractions=selected,
                                number_of_days=number_of_days,
                                start_latitude=user_latitude,
                                start_longitude=user_longitude,
                            )
                            if scheduled.get("success") is False:
                                raise RuntimeError(scheduled.get("message") or "Scheduling failed.")
                        except (ValueError, RuntimeError) as exc:
                            last_error = exc
                            continue
                        scheduled_choice = scheduled
                        selected_choice = list(selected)
                        break

                    # If no ranked prefix fits, find any individual attraction
                    # that can be scheduled instead of returning a hard error.
                    if scheduled_choice is None:
                        for item in ranked[1:]:
                            try:
                                scheduled_choice = scheduler.schedule(
                                    ranked_attractions=[item],
                                    number_of_days=number_of_days,
                                    start_latitude=user_latitude,
                                    start_longitude=user_longitude,
                                )
                                if scheduled_choice.get("success") is not False:
                                    selected_choice = [item]
                                    break
                                scheduled_choice = None
                            except (ValueError, RuntimeError) as exc:
                                last_error = exc

                    if scheduled_choice is None:
                        continue

                    scheduled_count = sum(len(day.get("items") or []) for day in scheduled_choice.get("days", []))
                    best_count = 0 if best_schedule is None else sum(
                        len(day.get("items") or []) for day in best_schedule.get("days", [])
                    )
                    choice_key = (scheduled_count, -profile_index, -radius_index, -schedule_index)
                    best_key = (-1, 0, 0, 0) if best_schedule is None else (
                        best_count,
                        -interest_profiles.index(best_profile),
                        -search_radii.index(best_relaxation["search_radius_km"]),
                        -next(index for index, (name, _) in enumerate(scheduler_profiles) if name == best_relaxation["schedule"]),
                    )
                    if choice_key > best_key:
                        best_schedule = scheduled_choice
                        best_recommendations = list(selected_choice or ranked[:scheduled_count])
                        best_profile = list(interest_profile)
                        best_relaxation = {
                            "search_radius_km": search_radius,
                            "schedule": schedule_name,
                            "used_dataset_supplement": dataset_supplement_used,
                        }

                    # Full results for the exact interests and standard hours
                    # cannot be improved by relaxing constraints further.
                    if scheduled_count >= len(ranked) and profile_index == 0 and radius_index == 0 and schedule_name == "standard":
                        break
                if best_schedule is not None and len(best_recommendations) >= effective_top_k and profile_index == 0 and radius_index == 0:
                    break
            if best_schedule is not None and len(best_recommendations) >= effective_top_k and profile_index == 0:
                break

        if best_schedule is None:
            # The schedule may be impossible because a source row has an
            # unusably long route or duration. Return one dataset activity
            # with a compact, clearly capped visit so the user still gets a
            # useful itinerary instead of a dead-end error.
            fallback_ranked = []
            for profile in interest_profiles:
                for search_radius in search_radii:
                    fallback_ranked = ranker.rank(
                        interests=profile,
                        destination=destination,
                        season=season,
                        user_latitude=user_latitude,
                        user_longitude=user_longitude,
                        max_distance_km=search_radius,
                        preferred_duration_hours=preferred_duration_hours,
                        top_k=effective_top_k,
                    )
                    fallback_ranked = _complete_destination_candidates(
                        ranker,
                        fallback_ranked,
                        district_catalog,
                        profile,
                        user_latitude,
                        user_longitude,
                        effective_top_k,
                        search_radius,
                    )
                    if fallback_ranked:
                        best_profile = list(profile)
                        best_relaxation = {"search_radius_km": search_radius, "schedule": "best_effort"}
                        break
                if fallback_ranked:
                    break
            if not fallback_ranked:
                # Last-resort retrieval directly from the trained attraction
                # table, scoped to the requested trained district. This covers
                # catalog rows whose interest feature vector is empty or whose
                # tags do not overlap the user's wording.
                requested = ranker.get_requested_destination(destination)
                district_id = str((requested or {}).get("district_id") or "").strip().lower()
                raw_attractions = getattr(ranker.knn, "attractions", None)
                if district_id and raw_attractions is not None and not raw_attractions.empty:
                    scoped = ranker.add_destination_metadata(raw_attractions.copy())
                    if "district_id" in scoped.columns:
                        scoped = scoped[
                            scoped["district_id"].astype(str).str.strip().str.lower() == district_id
                        ]
                    if not scoped.empty:
                        fallback_ranked = scoped.head(effective_top_k).to_dict("records")
                        best_profile = list(interests)
                        best_relaxation = {
                            "search_radius_km": max_distance_km,
                            "schedule": "best_effort",
                            "interest_match": "destination_catalog_fallback",
                        }
            if fallback_ranked:
                selected = fallback_ranked[:min(len(fallback_ranked), number_of_days)]
                days = [_empty_day(index + 1) for index in range(number_of_days)]
                for index, item in enumerate(selected):
                    day = days[index % max(1, number_of_days)]
                    day["items"].append({
                        "order": 1,
                        "attraction_id": str(item.get("attraction_id") or item.get("id") or item.get("attraction_name")),
                        "attraction_name": str(item.get("attraction_name") or item.get("name") or "Local attraction"),
                        "name": str(item.get("attraction_name") or item.get("name") or "Local attraction"),
                        "category": str(item.get("category") or "Local experience"),
                        "description": str(item.get("description") or "A recommended local experience from the destination dataset."),
                        "destination_id": item.get("destination_id"),
                        "destination_name": item.get("destination_name"),
                        "matched_interests": item.get("matched_interests") or [],
                        "recommendation_score": float(item.get("score") or item.get("final_score") or 0.0),
                        "final_score": float(item.get("score") or item.get("final_score") or 0.0),
                        "distance_from_previous_km": 0.0,
                        "travel_time_hours": 0.0,
                        "visit_duration_hours": 1.0,
                        "start_time": "9:00 AM",
                        "end_time": "10:00 AM",
                        "latitude": _finite_float(item.get("latitude"), user_latitude),
                        "longitude": _finite_float(item.get("longitude"), user_longitude),
                    })
                    day["total_attractions"] = len(day["items"])
                    day["total_visit_time_hours"] = float(day["total_attractions"])
                best_schedule = {"success": True, "number_of_days": number_of_days, "days": days}
                best_recommendations = selected
            if last_error:
                if best_schedule is None:
                    raise RuntimeError(str(last_error))
            if best_schedule is None:
                raise RuntimeError(f"No activity recommendations found for {destination}.")

        ranked_recommendations = best_recommendations
        candidates = list(best_recommendations)
        scheduled_itinerary = best_schedule

        scheduled_itinerary = _ensure_day_count(
            scheduled_itinerary,
            number_of_days,
        )

        itinerary_ga = ItineraryGA(
            population_size=40,
            generations=80,
            mutation_rate=0.15,
            crossover_rate=0.85,
            elite_size=4,
            random_seed=42,
        )

        optimization_result = {"optimized": False}
        if best_relaxation["schedule"] != "best_effort":
            try:
                optimization_result = itinerary_ga.optimize(
                    itinerary=scheduled_itinerary,
                    requested_interests=best_profile,
                )
            except (ValueError, RuntimeError) as exc:
                # The feasible greedy schedule is already usable. A failure
                # in the optional optimizer must not turn it into a dead end.
                best_relaxation = {
                    **best_relaxation,
                    "schedule": "greedy_fallback",
                    "optimization_skipped": True,
                }

        if optimization_result.get("optimized"):
            optimized_itinerary = _ensure_day_count(
                optimization_result.get("itinerary") or scheduled_itinerary,
                number_of_days,
            )
        else:
            # A single attraction, or a GA timeout, must still yield a trip.
            optimized_itinerary = scheduled_itinerary

        return {
            "destination": destination,
            "interests": interests,
            "season": season,
            "number_of_days": number_of_days,
            "recommendations": candidates or ranked_recommendations,
            "scheduled_itinerary": scheduled_itinerary,
            "optimized_itinerary": optimized_itinerary,
            "recommendation_count": len(candidates or ranked_recommendations),
            "requested_interests": list(interests),
            "matched_interest_profile": best_profile,
            "activity_fallback": {
                "used": best_profile != list(interests) or best_relaxation["schedule"] != "standard" or best_relaxation["search_radius_km"] != max_distance_km or best_relaxation.get("used_dataset_supplement", False),
                **best_relaxation,
            },
        }

    # ------------------------------------------------------------------
    # ADD ACTIVITIES TO EXISTING ITINERARY
    # ------------------------------------------------------------------

    def add_activities(
        self,
        itinerary: dict,
        activity_result: dict,
    ):
        """
        Attach optimized activities to the main itinerary.
        """

        optimized = activity_result.get(
            "optimized_itinerary",
            {},
        )

        days = (
            optimized.get("days")
            or optimized.get("itinerary")
            or []
        )

        itinerary["days"] = days

        itinerary["recommendations"] = activity_result.get(
            "recommendations",
            [],
        )

        itinerary["recommendation_count"] = activity_result.get(
            "recommendation_count",
            0,
        )

        return itinerary
    
    def generate_full_itinerary(
    self,
    *,
    origin: str,
    destination: str,
    interests: List[str],
    season: str,
    number_of_days: int,
    travelers: int,
    budget: float,
    user_latitude: float,
    user_longitude: float,
    origin_latitude: Optional[float] = None,
    origin_longitude: Optional[float] = None,
    rooms: Optional[int] = None,
    hotel_max_price_per_night: float = 6000.0,
    max_distance_km: float = 50.0,
    preferred_duration_hours: float = 2.0,
    top_k: int = 20,
    fare_type: str = "normal",
    ) -> Dict[str, Any]:

        if not origin:
            raise ValueError("Origin is required.")

        if not destination:
            raise ValueError("Destination is required.")

        if travelers <= 0:
            raise ValueError("travelers must be greater than 0.")

        if number_of_days <= 0:
            raise ValueError("number_of_days must be greater than 0.")

        if budget <= 0:
            raise ValueError("budget must be greater than 0.")

        if rooms is None:
            rooms = max(1, (travelers + 1) // 2)

        nights = max(1, number_of_days - 1)

        # ---------------------------------------------------------
        # 1. ACTIVITY / ITINERARY GENERATION
        # ---------------------------------------------------------
        activity_result = self.generate_activity_itinerary(
            destination=destination,
            interests=interests,
            season=season,
            number_of_days=number_of_days,
            user_latitude=user_latitude,
            user_longitude=user_longitude,
            max_distance_km=max_distance_km,
            preferred_duration_hours=preferred_duration_hours,
            top_k=top_k,
        )

        # ---------------------------------------------------------
        # 2. ACCOMMODATION
        # ---------------------------------------------------------
        accommodation_service = AccommodationService()

        accommodation_result = accommodation_service.recommend(
            destination=destination,
            latitude=user_latitude,
            longitude=user_longitude,
            travelers=travelers,
            nights=nights,
            max_price_npr=hotel_max_price_per_night,
            # Search a wide enough set to find a genuinely affordable room;
            # the first few nearest/relevance-ranked hotels may exceed the
            # whole-trip budget even when lower-cost dataset options exist.
            top_k=50,
            max_distance_km=max_distance_km,
        )

        if not accommodation_result:
            raise RuntimeError(
                f"No accommodation found for {destination}."
            )

        # AccommodationService may return several source-backed options.
        if isinstance(accommodation_result, list):
            if not accommodation_result:
                raise RuntimeError(
                    f"No accommodation found for {destination}."
                )
            selected_accommodation = accommodation_result[0]
            accommodation_options = accommodation_result
        else:
            selected_accommodation = accommodation_result
            accommodation_options = [accommodation_result]

        # ---------------------------------------------------------
        # 3. TRANSPORTATION
        # ---------------------------------------------------------
        transportation_service = TransportationService(
            fare_type=fare_type
        )

        transportation_result = transportation_service.best(
            origin=origin,
            destination=destination,
            origin_latitude=origin_latitude,
            origin_longitude=origin_longitude,
            destination_latitude=user_latitude,
            destination_longitude=user_longitude,
        )

        if not transportation_result:
            raise RuntimeError(
                f"No official DoTM transportation route found for "
                f"{origin} -> {destination}."
            )

        budget_tolerance = min(5000.0, max(500.0, float(budget) * 0.15))
        soft_budget_limit = float(budget) + budget_tolerance
        transport_total = float(transportation_result.get("total_fare_npr") or 0.0) * travelers
        affordable_options = [
            option for option in accommodation_options
            if float(option.get("total_cost_npr") or option.get("total_cost") or 0.0) + transport_total <= soft_budget_limit
        ]
        if affordable_options:
            selected_accommodation = min(
                affordable_options,
                key=lambda option: float(option.get("total_cost_npr") or option.get("total_cost") or 0.0),
            )
        fixed_costs = (
            float(selected_accommodation.get("total_cost_npr") or selected_accommodation.get("total_cost") or 0.0)
            + transport_total
        )
        optimizer_budget = max(soft_budget_limit, fixed_costs)

        # ---------------------------------------------------------
        # 4. BUDGET GENETIC ALGORITHM
        # ---------------------------------------------------------
        budget_ga = BudgetGA(
            population_size=40,
            generations=80,
            mutation_rate=0.15,
            crossover_rate=0.85,
            elite_size=4,
            random_seed=42,
        )

        budget_result = budget_ga.optimize(
            itinerary=activity_result["optimized_itinerary"],
            user_budget=optimizer_budget,
            travelers=travelers,
            rooms=rooms,
            accommodation_result=selected_accommodation,
            transportation_result=transportation_result,
        )

        if budget_result.get("optimized") is False:
            raise RuntimeError(
                "Budget constraints cannot be satisfied: "
                + str(budget_result.get("reason", "unknown budget constraint"))
            )

        estimated_total = float((budget_result.get("baseline_budget") or {}).get("total") or 0.0)
        optimizer_remaining = float(budget_result.get("remaining_budget") or 0.0)
        requested_remaining = max(0.0, float(budget) - float((budget_result.get("optimized_budget") or {}).get("total") or 0.0))
        budget_result["optimizer_remaining_budget_npr"] = round(optimizer_remaining, 2)
        budget_result["remaining_budget"] = round(requested_remaining, 2)
        budget_result["remaining_budget_npr"] = round(requested_remaining, 2)
        budget_flexibility = {
            "requested_budget_npr": float(budget),
            "tolerance_npr": round(budget_tolerance, 2),
            "soft_limit_npr": round(soft_budget_limit, 2),
            "optimizer_limit_npr": round(optimizer_budget, 2),
            "estimated_total_npr": round(estimated_total, 2),
            "estimated_over_requested_npr": round(max(0.0, estimated_total - float(budget)), 2),
        }
        budget_result["budget_flexibility"] = budget_flexibility
        if isinstance(budget_result.get("itinerary"), dict):
            budget_result["itinerary"]["budget_flexibility"] = budget_flexibility

        # ---------------------------------------------------------
        # 5. BUILD FINAL ITINERARY
        # ---------------------------------------------------------
        final_itinerary = budget_result.get(
            "final_itinerary",
            budget_result.get("itinerary", {}),
        )

        if not isinstance(final_itinerary, dict):
            final_itinerary = {}

        final_itinerary["origin"] = origin
        final_itinerary["destination"] = destination
        final_itinerary["interests"] = interests
        final_itinerary["season"] = season
        final_itinerary["duration_days"] = number_of_days
        final_itinerary["travelers"] = travelers
        final_itinerary["budget_npr"] = budget
        final_itinerary["budget_flexibility"] = budget_flexibility

        final_itinerary["transportation"] = transportation_result
        final_itinerary["accommodation"] = selected_accommodation

        padded = _ensure_day_count(
            {
                "days": activity_result["optimized_itinerary"].get(
                    "days",
                    activity_result["optimized_itinerary"].get(
                        "itinerary",
                        [],
                    ),
                )
            },
            number_of_days,
        )
        _attach_catalog_descriptions(
            padded["days"],
            activity_result.get("recommendations") or [],
        )
        final_itinerary["days"] = padded["days"]
        final_itinerary["total_attractions"] = padded["total_attractions"]

        # ---------------------------------------------------------
        # 6. SOURCE METADATA
        # ---------------------------------------------------------
        sources = {
            "transportation": transportation_result.get(
                "source_type",
                "dotm_official_fare",
            ),
            "accommodation": selected_accommodation.get(
                "price_source",
                "verified_accommodation_dataset",
            ),
            "activities": "smarttrip_recommendation_dataset",
            "budget_optimization": "genetic_algorithm",
        }

        return {
            "input": {
                "origin": origin,
                "destination": destination,
                "interests": interests,
                "season": season,
                "number_of_days": number_of_days,
                "travelers": travelers,
                "budget_npr": budget,
                "rooms": rooms,
            },
            "transportation": transportation_result,
            "accommodation": selected_accommodation,
            "activities": activity_result,
            "budget_optimization": budget_result,
            "final_itinerary": final_itinerary,
            "sources": sources,
        }

    # ------------------------------------------------------------------
    # BUDGET
    # ------------------------------------------------------------------

    def calculate_budget(
        self,
        itinerary: dict,
        travelers: int,
        nights: int,
        accommodation: Optional[dict] = None,
        food: Optional[dict] = None,
        attractions: Optional[list[dict]] = None,
    ):
        """
        Calculate the verified budget for an itinerary.

        Transportation uses the real DoTM fare returned by
        TransportationService.
        """

        budget_service = BudgetService(
            travelers=travelers,
            nights=nights,
        )

        transportation = None

        if itinerary.get("transportation"):
            transportation = itinerary["transportation"][0]

        result = budget_service.calculate(
            accommodation=accommodation,
            food=food,
            transport=None,
            attractions=attractions,
        )

        # --------------------------------------------------------------
        # REAL DoTM TRANSPORTATION
        # --------------------------------------------------------------

        if transportation:
            transport_result = (
                budget_service.transportation_result_cost(
                    transportation
                )
            )

            result["components"]["transport"] = transport_result

        # --------------------------------------------------------------
        # RECALCULATE TOTALS
        # --------------------------------------------------------------

        available_components = [
            component
            for component in result["components"].values()
            if component["available"]
        ]

        if not available_components:
            result["available"] = False
            result["total_min_npr"] = None
            result["total_expected_npr"] = None
            result["total_max_npr"] = None

            return result

        result["available"] = True

        result["total_min_npr"] = round(
            sum(
                component["min_npr"]
                for component in available_components
            ),
            2,
        )

        result["total_expected_npr"] = round(
            sum(
                component["expected_npr"]
                for component in available_components
            ),
            2,
        )

        result["total_max_npr"] = round(
            sum(
                component["max_npr"]
                for component in available_components
            ),
            2,
        )

        return result

    # ------------------------------------------------------------------
    # TRANSPORTATION
    # ------------------------------------------------------------------

    def get_transportation(
        self,
        origin: str,
        destination: str,
        top_k: int = 3,
        fare_type: str = "normal",
    ):
        """
        Get real transportation routes between two locations.

        Data source:
            Official Department of Transport Management (DoTM)
            passenger fare dataset.
        """

        # TransportationService is configured with the fare type,
        # therefore create a service for the requested fare type.
        if fare_type != self.transport_service.fare_type:
            service = TransportationService(
                beam_width=self.transport_service.searcher.beam_width,
                max_legs=self.transport_service.searcher.max_legs,
                fare_type=fare_type,
                fare_weight=self.transport_service.searcher.fare_weight,
                distance_weight=self.transport_service.searcher.distance_weight,
            )
        else:
            service = self.transport_service

        return service.recommend(
            origin=origin,
            destination=destination,
            top_k=top_k,
        )

    def get_best_transportation(
        self,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Return the best available transportation route.

        The requested fare type is actually applied.
        """

        if fare_type != self.transport_service.fare_type:
            service = TransportationService(
                beam_width=self.transport_service.searcher.beam_width,
                max_legs=self.transport_service.searcher.max_legs,
                fare_type=fare_type,
                fare_weight=self.transport_service.searcher.fare_weight,
                distance_weight=self.transport_service.searcher.distance_weight,
            )
        else:
            service = self.transport_service

        return service.best(
            origin=origin,
            destination=destination,
        )

    def get_direct_transportation(
        self,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Return a direct DoTM route if one exists.
        """

        if fare_type != self.transport_service.fare_type:
            service = TransportationService(
                beam_width=self.transport_service.searcher.beam_width,
                max_legs=self.transport_service.searcher.max_legs,
                fare_type=fare_type,
                fare_weight=self.transport_service.searcher.fare_weight,
                distance_weight=self.transport_service.searcher.distance_weight,
            )
        else:
            service = self.transport_service

        return service.direct(
            origin=origin,
            destination=destination,
        )

    # ------------------------------------------------------------------
    # TRANSPORTATION FOR ITINERARY
    # ------------------------------------------------------------------

    def add_transportation(
        self,
        itinerary: dict,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Add transportation information to an itinerary.

        total_fare_npr returned by TransportationService is the
        fare per traveler. The itinerary total is calculated using
        the number of travelers.
        """

        transport = self.get_best_transportation(
            origin=origin,
            destination=destination,
            fare_type=fare_type,
        )

        if transport is None:
            return itinerary

        if "transportation" not in itinerary:
            itinerary["transportation"] = []

        itinerary["transportation"].append(transport)

        travelers = max(
            1,
            int(itinerary.get("travelers", 1)),
        )

        route_cost = (
            float(transport["total_fare_npr"])
            * travelers
        )

        current_cost = float(
            itinerary.get(
                "total_transport_cost_npr",
                0.0,
            )
        )

        itinerary["total_transport_cost_npr"] = (
            current_cost + route_cost
        )

        return itinerary

    # ------------------------------------------------------------------
    # COMPLETE TRANSPORT CHAIN
    # ------------------------------------------------------------------

    def build_transport_chain(
        self,
        locations: list[str],
        fare_type: str = "normal",
    ):
        """
        Build transportation between consecutive itinerary locations.

        Example:

            Kathmandu
                ↓
            Pokhara
                ↓
            Sarangkot
        """

        routes = []

        if len(locations) < 2:
            return routes

        for i in range(len(locations) - 1):
            origin = locations[i]
            destination = locations[i + 1]

            route = self.get_best_transportation(
                origin=origin,
                destination=destination,
                fare_type=fare_type,
            )

            if route is None:
                continue

            routes.append(route)

        return routes

    # ------------------------------------------------------------------
    # ITINERARY TRANSPORT COST
    # ------------------------------------------------------------------

    def calculate_transport_cost(
        self,
        routes: list[dict],
        travelers: int = 1,
    ) -> float:
        """
        Calculate total transportation cost for all routes.

        TransportationService returns fare per traveler.
        """

        travelers = max(1, int(travelers))

        per_person_total = sum(
            float(route.get("total_fare_npr", 0))
            for route in routes
        )

        return round(
            per_person_total * travelers,
            2,
        )

    # ------------------------------------------------------------------
    # SIMPLE ITINERARY CREATION
    # ------------------------------------------------------------------

    def create_basic_itinerary(
        self,
        origin: str,
        destination: str,
        duration_days: int,
        travelers: int = 1,
        budget_npr: float = 0.0,
        fare_type: str = "normal",
    ):
        """
        Create the initial itinerary structure.

        Transportation comes from the official DoTM dataset.
        """

        travelers = max(1, int(travelers))
        duration_days = max(1, int(duration_days))

        itinerary = {
            "origin": origin,
            "destination": destination,
            "duration_days": duration_days,
            "travelers": travelers,
            "budget_npr": float(budget_npr),
            "transportation": [],
            "days": [],
            "total_transport_cost_npr": 0.0,
            "total_accommodation_cost_npr": 0.0,
            "total_food_cost_npr": 0.0,
            "total_activity_cost_npr": 0.0,
            "total_cost_npr": 0.0,
        }

        route = self.get_best_transportation(
            origin=origin,
            destination=destination,
            fare_type=fare_type,
        )

        if route is not None:
            itinerary["transportation"].append(route)

            itinerary["total_transport_cost_npr"] = (
                float(route["total_fare_npr"])
                * travelers
            )

        return itinerary


# ----------------------------------------------------------------------
# MANUAL TEST
# ----------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 80)
    print("SMARTTRIP AI - ITINERARY SERVICE")
    print("=" * 80)

    service = ItineraryService()

    print("\nTesting:")
    print("Kakadbhitta -> Pokhara")
    print("-" * 80)

    # --------------------------------------------------------------
    # Test 1: 2 travelers, normal fare
    # --------------------------------------------------------------

    itinerary = service.create_basic_itinerary(
        origin="Kakadbhitta",
        destination="Pokhara",
        duration_days=3,
        travelers=2,
        budget_npr=30000,
        fare_type="normal",
    )

    print("\nITINERARY")
    print("-" * 80)

    print(f"Origin       : {itinerary['origin']}")
    print(f"Destination  : {itinerary['destination']}")
    print(f"Duration     : {itinerary['duration_days']} days")
    print(f"Travelers    : {itinerary['travelers']}")
    print(f"Budget       : NPR {itinerary['budget_npr']:,.2f}")

    # --------------------------------------------------------------
    # Transportation
    # --------------------------------------------------------------

    print("\nTRANSPORTATION")
    print("-" * 80)

    for route in itinerary["transportation"]:

        print(
            f"{route['origin']} -> "
            f"{route['destination']}"
        )

        print(
            f"Distance     : "
            f"{route['total_distance_km']} km"
        )

        print(
            f"Fare/person  : "
            f"NPR {route['total_fare_npr']:,.2f}"
        )

        print(
            f"Travelers    : "
            f"{itinerary['travelers']}"
        )

        print(
            f"Total fare   : "
            f"NPR {itinerary['total_transport_cost_npr']:,.2f}"
        )

        print(
            f"Fare type    : "
            f"{route['fare_type']}"
        )

        print(
            f"Source       : "
            f"{route['source_type']}"
        )

    # --------------------------------------------------------------
    # Test transport cost independently
    # --------------------------------------------------------------

    transport_cost = service.calculate_transport_cost(
        itinerary["transportation"],
        travelers=itinerary["travelers"],
    )

    print(
        f"\nCalculated transport cost : "
        f"NPR {transport_cost:,.2f}"
    )

    # --------------------------------------------------------------
    # Budget
    # --------------------------------------------------------------

    print("\nBUDGET")
    print("-" * 80)

    budget = service.calculate_budget(
        itinerary=itinerary,
        travelers=2,
        nights=2,
    )

    transport = budget["components"]["transport"]

    print(
        f"Transport source : "
        f"{transport.get('source')}"
    )

    print(
        f"Fare type        : "
        f"{transport.get('fare_type')}"
    )

    print(
        f"Distance         : "
        f"{transport.get('distance_km')} km"
    )

    print(
        f"Transport total  : "
        f"NPR {transport['expected_npr']:,.2f}"
    )

    print(
        f"Budget available : "
        f"{budget['available']}"
    )

    print(
        f"Expected total   : "
        f"NPR {budget['total_expected_npr']:,.2f}"
    )

        # --------------------------------------------------------------
    # ACTIVITY RECOMMENDATION + SCHEDULING
    # --------------------------------------------------------------

    print("\nACTIVITY RECOMMENDATION")
    print("-" * 80)

    activity_result = service.generate_activity_itinerary(
        destination="Lalitpur",
        interests=["culture", "heritage"],
        season="autumn",
        number_of_days=2,
        user_latitude=27.6667,
        user_longitude=85.3333,
        max_distance_km=50,
        preferred_duration_hours=2.0,
        top_k=20,
    )

    print(
        f"Recommendations : "
        f"{activity_result['recommendation_count']}"
    )

    optimized = activity_result["optimized_itinerary"]

    days = (
        optimized.get("days")
        or optimized.get("itinerary")
        or []
    )

    print(
        f"Scheduled days  : "
        f"{len(days)}"
    )

    for index, day in enumerate(days, start=1):

        print(f"\nDay {index}")

        items = (
            day.get("attractions")
            or day.get("items")
            or day.get("places")
            or day.get("stops")
            or []
        )

        for item in items:

            if isinstance(item, dict):
                name = (
                    item.get("attraction_name")
                    or item.get("name")
                    or item.get("place_name")
                    or "Unknown"
                )
            else:
                name = str(item)

            print(f"  - {name}")

    print("\n" + "=" * 80)
    print("ITINERARY SERVICE TEST COMPLETE")
    print("=" * 80)
