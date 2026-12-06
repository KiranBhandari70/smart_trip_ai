# End-to-end itinerary orchestration service for Smart Trip AI.
# Coordinates attraction ranking, daily greedy scheduling, GA route optimization, DoTM bus fares, hotel selection, local foods, and GA budget allocation.

import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from models.optimization.budget_ga import BudgetGA
from models.optimization.greedy_scheduler import GreedyScheduler
from models.optimization.itinerary_ga import ItineraryGA
from models.recommendation.recommendation_ranker import RecommendationRanker
from services.accommodation_service import AccommodationService
from services.destination_scope import destination_coordinates, validate_trained_destination
from services.district_boundaries import haversine_km, is_within_nepal_bounds
from services.transportation_service import TransportationService


# Maximum sightseeing stops per day and paths to processed CSV datasets
MAX_ATTRACTIONS_PER_DAY = 6
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PROCESSED_DIR = DATA_DIR / "processed"

# Related interest map used to gradually broaden attraction search when strict tags return too few stops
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


# Build progressively broader lists of interest tags (exact, neighbor-expanded, and general fallback)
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


# Create a blank day schedule template when padding multi-day itineraries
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


# Convert a value to a finite float or return the fallback number when missing or invalid
def _finite_float(value: Any, fallback: float) -> float:
    try:
        number = float(value)
        return number if math.isfinite(number) else float(fallback)
    except (TypeError, ValueError):
        return float(fallback)


# Convert a value to a finite float or return None when missing or non-numeric
def _optional_float(value: Any) -> Optional[float]:
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


# Top up ranked attractions with other stops and local experiences from the same district if candidates are sparse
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
    # Score remaining attractions in the same district so multi-day trips have enough unique places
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
    combined = candidates + extras
    # Supplement with district entries from local_experiences.csv when small rural towns need more activities
    if len(combined) < min(top_k, 12) and not district_catalog.empty:
        district_id = str(district_catalog.iloc[0].get("district_id") or "").strip().lower()
        dest_ids = _district_destination_ids(ranker, district_id)
        dest_meta = {}
        destinations_df = getattr(ranker, "destinations", None)
        if destinations_df is not None and not destinations_df.empty:
            for _, drow in destinations_df.iterrows():
                did = str(drow.get("destination_id") or "").strip().lower()
                if did:
                    dest_meta[did] = {
                        "destination_id": str(drow.get("destination_id") or "").strip(),
                        "destination_name": str(drow.get("destination_name") or "").strip(),
                        "latitude": _finite_float(drow.get("latitude"), latitude),
                        "longitude": _finite_float(drow.get("longitude"), longitude),
                    }
        seen_names = {
            str(item.get("attraction_name") or item.get("name") or "").strip().lower()
            for item in combined
        }
        exp_path = PROCESSED_DIR / "local_experiences.csv"
        if exp_path.exists() and dest_ids:
            try:
                exp_df = pd.read_csv(exp_path)
                exp_df["dest_id_clean"] = exp_df["destination_id"].astype(str).str.strip().str.lower()
                scoped_exp = exp_df[exp_df["dest_id_clean"].isin(dest_ids)]
                for idx, row in scoped_exp.iterrows():
                    name = str(row.get("experience_name") or "").strip()
                    exp_id = str(row.get("experience_id") or f"EXP_{idx}").strip()
                    if not name or name.lower() in seen_names or exp_id.lower() in seen:
                        continue
                    seen_names.add(name.lower())
                    seen.add(exp_id.lower())
                    d_clean = str(row.get("destination_id") or "").strip().lower()
                    d_info = dest_meta.get(d_clean, {})
                    lat_val = float(d_info.get("latitude") or latitude) + ((len(combined) % 5) - 2) * 0.002
                    lon_val = float(d_info.get("longitude") or longitude) + ((len(combined) % 5) - 2) * 0.002
                    dur_val = _optional_float(row.get("duration_hours")) or 1.5
                    dur_val = max(0.75, min(2.5, dur_val))
                    avg_cost = _optional_float(row.get("avg_cost_npr")) or _optional_float(row.get("min_cost_npr"))
                    combined.append({
                        "attraction_id": exp_id,
                        "attraction_name": name,
                        "name": name,
                        "category": str(row.get("experience_type") or "Local Experience").strip(),
                        "description": str(row.get("description") or f"{name} experience.").strip(),
                        "destination_id": d_info.get("destination_id") or row.get("destination_id"),
                        "destination_name": d_info.get("destination_name") or "",
                        "district_id": district_id.upper(),
                        "latitude": lat_val,
                        "longitude": lon_val,
                        "visit_duration_hours": dur_val,
                        "estimated_cost_npr": avg_cost if avg_cost and avg_cost > 0 else 200.0,
                        "score": 0.55,
                        "final_score": 0.55,
                        "recommendation_score": 0.55,
                        "interest_match": 0.5,
                        "matched_interests": list(interests[:2]),
                        "distance_km": 2.0,
                    })
                    if len(combined) >= top_k:
                        break
            except Exception:
                pass
    return combined[:top_k]


# Estimate a realistic Nepal entry ticket or activity fee in NPR based on attraction type keywords
def _estimate_category_cost_npr(name: str, category: str) -> float:
    text = f"{name} {category}".lower()
    if any(k in text for k in ("national park", "safari", "wildlife", "conservation", "breeding", "zoo", "rafting", "zipline", "paragliding", "cable car")):
        return 500.0
    if any(k in text for k in ("boating", "kayak", "canoe", "lake", "cruise", "cultural show", "dance")):
        return 350.0
    if any(k in text for k in ("durbar", "unesco", "palace", "museum", "fort", "dzong")):
        return 250.0
    if any(k in text for k in ("cave", "gorge", "waterfall", "falls", "botanical", "garden", "wetland")):
        return 150.0
    if any(k in text for k in ("viewpoint", "sunrise", "sunset", "hill", "tower", "danda", "sarangkot", "nagarkot", "peace pagoda")):
        return 100.0
    if any(k in text for k in ("temple", "stupa", "monastery", "gompa", "shrine", "pilgrimage", "chorten", "heritage")):
        return 100.0
    return 150.0


# Populate entry_fee_npr and estimated_cost_npr on scheduled attractions using CSV datasets or category rules
def _assign_attraction_costs(
    days: list[dict],
    recommendations: list[dict],
    ranker,
    district_id: str,
) -> None:
    dest_ids = _district_destination_ids(ranker, district_id)
    cost_by_keyword: list[tuple[str, float]] = []

    for csv_name, name_col in (("activities.csv", "activity_name"), ("local_experiences.csv", "experience_name")):
        csv_path = PROCESSED_DIR / csv_name
        if not csv_path.exists():
            continue
        try:
            df = pd.read_csv(csv_path)
            if dest_ids and "destination_id" in df.columns:
                df["dest_id_clean"] = df["destination_id"].astype(str).str.strip().str.lower()
                scoped = df[df["dest_id_clean"].isin(dest_ids)]
                if not scoped.empty:
                    df = scoped
            for _, row in df.iterrows():
                label = str(row.get(name_col) or "").strip().lower()
                cost = _optional_float(row.get("avg_cost_npr")) or _optional_float(row.get("min_cost_npr"))
                if label and cost is not None and cost > 0:
                    cost_by_keyword.append((label, round(float(cost), 2)))
        except Exception:
            pass

    # Helper to resolve a single stop's NPR fee from existing fields, CSV matches, or category defaults
    def resolve_cost(item: dict) -> float:
        for field in ("estimated_cost_npr", "entry_fee_npr", "cost_npr", "avg_cost_npr", "price_npr"):
            existing = _optional_float(item.get(field))
            if existing is not None and existing > 0:
                return round(existing, 2)
        name = str(item.get("attraction_name") or item.get("name") or "").strip()
        category = str(item.get("category") or "").strip()
        name_lower = name.lower()
        for kw, kw_cost in cost_by_keyword:
            if kw in name_lower or name_lower in kw:
                return min(kw_cost, 1500.0)
        return _estimate_category_cost_npr(name, category)

    rec_cost_map: dict[str, float] = {}
    for rec in recommendations or []:
        if not isinstance(rec, dict):
            continue
        cost_val = resolve_cost(rec)
        rec["estimated_cost_npr"] = cost_val
        rec["entry_fee_npr"] = cost_val
        rec["price_source"] = "smarttrip_activity_cost_dataset"
        rec_id = str(rec.get("attraction_id") or rec.get("id") or "").strip().lower()
        if rec_id:
            rec_cost_map[rec_id] = cost_val

    for day in days or []:
        if not isinstance(day, dict):
            continue
        for item in day.get("items") or []:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get("attraction_id") or item.get("id") or "").strip().lower()
            cost_val = rec_cost_map.get(item_id) or resolve_cost(item)
            item["estimated_cost_npr"] = cost_val
            item["entry_fee_npr"] = cost_val
            item["price_source"] = "smarttrip_activity_cost_dataset"


# Normalize an itinerary dictionary so it has the exact requested number of sequential day objects
def _ensure_day_count(itinerary: Any, number_of_days: int) -> dict:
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


# Fill missing descriptions on scheduled daily stops using the recommendation catalog
def _attach_catalog_descriptions(days: list, recommendations: list) -> None:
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


# Collect all destination_id strings belonging to a given trained district
def _district_destination_ids(ranker, district_id: str) -> set[str]:
    destinations = getattr(ranker, "destinations", None)
    if destinations is None or destinations.empty or "district_id" not in destinations.columns:
        return set()
    scoped = destinations[
        destinations["district_id"].astype(str).str.strip().str.lower() == district_id.lower()
    ]
    return {
        str(value).strip().lower()
        for value in scoped.get("destination_id", [])
        if str(value).strip()
    }


# Recommend authentic local dishes and typical NPR meal price ranges from food.csv for the target district
def _recommend_local_foods(ranker, district_id: str, destination: str, limit: int = 6) -> list[dict]:
    food_path = PROCESSED_DIR / "food.csv"
    exp_path = PROCESSED_DIR / "local_experiences.csv"
    if not food_path.exists():
        return []
    try:
        food_df = pd.read_csv(food_path)
    except Exception:
        return []

    dest_ids = _district_destination_ids(ranker, district_id)
    food_df["dest_id_clean"] = food_df["destination_id"].astype(str).str.strip().str.lower()
    scoped = food_df[food_df["dest_id_clean"].isin(dest_ids)].copy() if dest_ids else pd.DataFrame()
    if scoped.empty:
        scoped = food_df[
            food_df["destination_name"].astype(str).str.strip().str.lower() == destination.strip().lower()
        ].copy()
    if scoped.empty:
        return []

    food_exp_costs: list[float] = []
    if exp_path.exists():
        try:
            exp_df = pd.read_csv(exp_path)
            exp_df["dest_id_clean"] = exp_df["destination_id"].astype(str).str.strip().str.lower()
            scoped_exp = exp_df[
                exp_df["dest_id_clean"].isin(dest_ids)
                & exp_df["experience_type"].astype(str).str.lower().str.contains("food", na=False)
            ]
            for _, row in scoped_exp.iterrows():
                avg_val = _optional_float(row.get("avg_cost_npr"))
                if avg_val and avg_val > 0:
                    food_exp_costs.append(avg_val)
        except Exception:
            pass

    default_meal_cost = round(sum(food_exp_costs) / len(food_exp_costs), 0) if food_exp_costs else 450.0
    dest_clean = destination.strip().lower()
    scoped["exact_dest"] = (
        scoped["destination_name"].astype(str).str.strip().str.lower() == dest_clean
    )
    scoped = scoped.sort_values(by=["exact_dest", "food_id"], ascending=[False, True])

    results = []
    for _, row in scoped.head(limit).iterrows():
        food_name = str(row.get("food_name") or "Local Specialty").strip()
        food_type = str(row.get("food_type") or "Local Cuisine").strip()
        meal_type = str(row.get("meal_type") or "Lunch / Dinner").strip()
        exp_type = str(row.get("experience_type") or "Local Restaurant").strip()
        loc_name = str(row.get("destination_name") or destination).strip()
        desc = str(row.get("description") or f"Authentic {food_name} in {loc_name}.").strip()
        avg_cost = _optional_float(row.get("average_cost_npr"))
        if avg_cost is None or avg_cost <= 0:
            if "street food" in exp_type.lower() or "snack" in meal_type.lower() or "breakfast" in meal_type.lower():
                avg_cost = 250.0
            else:
                avg_cost = default_meal_cost
        price_range = f"NPR {int(max(100, avg_cost * 0.7))} - {int(avg_cost * 1.3)}"
        results.append({
            "food_id": str(row.get("food_id") or ""),
            "name": food_name,
            "food_name": food_name,
            "cuisine": f"{food_type} ({meal_type})",
            "food_type": food_type,
            "meal_type": meal_type,
            "experience_type": exp_type,
            "location": f"{loc_name} ({exp_type})",
            "destination_name": loc_name,
            "estimated_cost_npr": float(avg_cost),
            "priceRange": price_range,
            "description": desc,
        })
    return results


# Build actionable upgrade suggestions and money-saving alternatives based on the user's trip budget
def _build_budget_recommendations(
    *,
    ranker,
    district_id: str,
    destination: str,
    user_budget: float,
    baseline_budget: dict,
    optimized_budget: dict,
    remaining_budget: float,
    travelers: int,
    selected_accommodation: dict,
    accommodation_options: list[dict],
    local_foods: list[dict],
) -> dict:
    baseline_total = float(baseline_budget.get("total") or 0.0)
    selected_hotel_cost = float(
        selected_accommodation.get("total_cost_npr")
        or selected_accommodation.get("total_cost")
        or 0.0
    )
    selected_hotel_name = str(selected_accommodation.get("hotel_name") or "").strip()

    dest_ids = _district_destination_ids(ranker, district_id)
    upgrade_options: list[dict] = []
    cheaper_alternatives: list[dict] = []

    act_path = PROCESSED_DIR / "activities.csv"
    exp_path = PROCESSED_DIR / "local_experiences.csv"

    paid_candidates: list[dict] = []
    low_cost_candidates: list[dict] = []

    if act_path.exists():
        try:
            act_df = pd.read_csv(act_path)
            act_df["dest_id_clean"] = act_df["destination_id"].astype(str).str.strip().str.lower()
            scoped_act = act_df[act_df["dest_id_clean"].isin(dest_ids)] if dest_ids else pd.DataFrame()
            for _, row in scoped_act.iterrows():
                name = str(row.get("activity_name") or "").strip()
                cat = str(row.get("category") or "Activity").strip()
                avg_cost = _optional_float(row.get("avg_cost_npr"))
                min_cost = _optional_float(row.get("min_cost_npr")) or avg_cost
                est_label = str(row.get("estimated_cost_npr") or "").strip()
                if not name:
                    continue
                if avg_cost and avg_cost >= 600:
                    paid_candidates.append({
                        "title": name,
                        "category": cat,
                        "type": "activity",
                        "cost_per_person_npr": round(avg_cost, 2),
                        "total_cost_npr": round(avg_cost * travelers, 2),
                        "price_label": est_label or f"NPR {int(avg_cost)}/person",
                        "description": f"{cat} experience in {destination} (best season: {row.get('best_season', 'Year-round')}).",
                    })
                elif min_cost is not None and min_cost <= 500:
                    low_cost_candidates.append({
                        "title": name,
                        "category": cat,
                        "type": "activity",
                        "cost_per_person_npr": round(min_cost, 2),
                        "total_cost_npr": round(min_cost * travelers, 2),
                        "savings_npr": 0.0,
                        "recommendation_text": (
                            f"Budget-friendly activity: {name} ({cat}) costs ~NPR {int(min_cost)}/person "
                            f"(NPR {int(min_cost * travelers)} total for {travelers} traveler{'s' if travelers > 1 else ''})."
                        ),
                        "description": f"Low-cost {cat.lower()} option in {destination}.",
                    })
        except Exception:
            pass

    if exp_path.exists():
        try:
            exp_df = pd.read_csv(exp_path)
            exp_df["dest_id_clean"] = exp_df["destination_id"].astype(str).str.strip().str.lower()
            scoped_exp = exp_df[exp_df["dest_id_clean"].isin(dest_ids)] if dest_ids else pd.DataFrame()
            for _, row in scoped_exp.iterrows():
                name = str(row.get("experience_name") or "").strip()
                cat = str(row.get("experience_type") or "Local Experience").strip()
                desc = str(row.get("description") or "").strip()
                avg_cost = _optional_float(row.get("avg_cost_npr"))
                est_label = str(row.get("estimated_cost_npr") or "").strip()
                if not name:
                    continue
                if avg_cost and avg_cost >= 500:
                    paid_candidates.append({
                        "title": name,
                        "category": cat,
                        "type": "local_experience",
                        "cost_per_person_npr": round(avg_cost, 2),
                        "total_cost_npr": round(avg_cost * travelers, 2),
                        "price_label": est_label or f"NPR {int(avg_cost)}/person",
                        "description": desc or f"Authentic {cat.lower()} experience in {destination}.",
                    })
                elif "free" in est_label.lower() or (avg_cost is not None and avg_cost <= 300):
                    cost_val = avg_cost or 0.0
                    low_cost_candidates.append({
                        "title": name,
                        "category": cat,
                        "type": "local_experience",
                        "cost_per_person_npr": round(cost_val, 2),
                        "total_cost_npr": round(cost_val * travelers, 2),
                        "savings_npr": 0.0,
                        "recommendation_text": (
                            f"Low-cost local experience: {name} ({est_label or 'Free'}) — {desc[:110]}"
                        ),
                        "description": desc,
                    })
        except Exception:
            pass

    paid_candidates.sort(key=lambda item: float(item["total_cost_npr"]))
    seen_titles: set[str] = set()
    for candidate in paid_candidates:
        title_key = candidate["title"].lower()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        group_cost = float(candidate["total_cost_npr"])
        new_total = baseline_total + group_cost
        extra_needed = max(0.0, round(new_total - user_budget, 2))
        if extra_needed > 0:
            rec_text = (
                f"If you increase budget by NPR {int(round(extra_needed)):,} -> "
                f"you can experience {candidate['title']} ({candidate['category']}, "
                f"~NPR {int(round(group_cost)):,} total for {travelers} traveler{'s' if travelers > 1 else ''})."
            )
        else:
            rec_text = (
                f"Within your remaining NPR {int(round(remaining_budget)):,} buffer (or +NPR {int(round(group_cost)):,} on top of base plan) -> "
                f"you can add {candidate['title']} ({candidate['category']})."
            )
        upgrade_options.append({
            **candidate,
            "additional_budget_needed_npr": extra_needed,
            "recommendation_text": rec_text,
        })
        if len(upgrade_options) >= 3:
            break

    better_hotels = [
        opt for opt in (accommodation_options or [])
        if str(opt.get("hotel_name") or "").strip() != selected_hotel_name
        and float(opt.get("total_cost_npr") or opt.get("total_cost") or 0.0) > selected_hotel_cost
    ]
    better_hotels.sort(
        key=lambda opt: (
            float(opt.get("total_cost_npr") or opt.get("total_cost") or 0.0) - selected_hotel_cost,
            -float(opt.get("rating") or opt.get("final_score") or 0.0),
        )
    )
    if better_hotels:
        up_hotel = better_hotels[0]
        up_cost = float(up_hotel.get("total_cost_npr") or up_hotel.get("total_cost") or 0.0)
        cost_diff = round(up_cost - selected_hotel_cost, 2)
        extra_needed = max(0.0, round((baseline_total + cost_diff) - user_budget, 2))
        hotel_title = f"{up_hotel.get('hotel_name', 'Upgraded Hotel')} ({up_hotel.get('room_name', 'Deluxe Room')})"
        upgrade_options.append({
            "title": hotel_title,
            "category": "Accommodation Upgrade",
            "type": "accommodation",
            "cost_per_person_npr": round(cost_diff / max(1, travelers), 2),
            "total_cost_npr": round(up_cost, 2),
            "additional_budget_needed_npr": extra_needed if extra_needed > 0 else cost_diff,
            "recommendation_text": (
                f"If you increase accommodation budget by NPR {int(round(cost_diff)):,} -> "
                f"you can upgrade your stay to {hotel_title} "
                f"(NPR {int(round(float(up_hotel.get('price_per_night_npr') or 0))):,}/night)."
            ),
            "description": f"Higher-tier stay in {destination} at {up_hotel.get('hotel_name')}.",
        })

    cheaper_hotels = [
        opt for opt in (accommodation_options or [])
        if str(opt.get("hotel_name") or "").strip() != selected_hotel_name
        and 0 < float(opt.get("total_cost_npr") or opt.get("total_cost") or 0.0) < selected_hotel_cost
    ]
    cheaper_hotels.sort(
        key=lambda opt: float(opt.get("total_cost_npr") or opt.get("total_cost") or 0.0)
    )
    for cheap_hotel in cheaper_hotels[:2]:
        cheap_cost = float(cheap_hotel.get("total_cost_npr") or cheap_hotel.get("total_cost") or 0.0)
        savings = round(selected_hotel_cost - cheap_cost, 2)
        hotel_title = f"{cheap_hotel.get('hotel_name', 'Budget Hotel')} ({cheap_hotel.get('room_name', 'Standard Room')})"
        cheaper_alternatives.append({
            "title": hotel_title,
            "category": "Budget Accommodation",
            "type": "accommodation",
            "cost_per_person_npr": round(cheap_cost / max(1, travelers), 2),
            "total_cost_npr": round(cheap_cost, 2),
            "savings_npr": savings,
            "recommendation_text": (
                f"Save NPR {int(round(savings)):,} on accommodation by choosing {hotel_title} "
                f"at NPR {int(round(float(cheap_hotel.get('price_per_night_npr') or 0))):,}/night."
            ),
            "description": f"Verified lower-cost stay in {destination}.",
        })

    for item in low_cost_candidates[:2]:
        cheaper_alternatives.append(item)

    street_foods = [
        food for food in (local_foods or [])
        if float(food.get("estimated_cost_npr") or 500.0) <= 350.0
    ]
    if street_foods:
        sf = street_foods[0]
        cheaper_alternatives.append({
            "title": f"{sf['name']} ({sf['experience_type']})",
            "category": "Budget Local Dining",
            "type": "food",
            "cost_per_person_npr": float(sf["estimated_cost_npr"]),
            "total_cost_npr": round(float(sf["estimated_cost_npr"]) * travelers, 2),
            "savings_npr": round(max(0.0, (450.0 - float(sf["estimated_cost_npr"])) * travelers), 2),
            "recommendation_text": (
                f"Dine locally on {sf['name']} ({sf['priceRange']}) at {sf['location']} "
                f"to keep daily meal costs low while enjoying authentic {destination} flavors."
            ),
            "description": sf["description"],
        })

    within_budget = baseline_total <= user_budget
    status = "within_budget" if within_budget else "slightly_over_budget"
    if within_budget:
        summary = (
            f"Your estimated trip cost (NPR {int(round(baseline_total)):,}) is within your "
            f"NPR {int(round(user_budget)):,} budget with NPR {int(round(remaining_budget)):,} remaining."
        )
    else:
        over_by = round(baseline_total - user_budget, 2)
        summary = (
            f"Your baseline trip estimate (NPR {int(round(baseline_total)):,}) is NPR {int(round(over_by)):,} "
            f"above your requested NPR {int(round(user_budget)):,} budget; see cheaper alternatives below or "
            f"increase your budget slightly."
        )

    return {
        "status": status,
        "within_budget": within_budget,
        "summary": summary,
        "requested_budget_npr": round(float(user_budget), 2),
        "estimated_total_npr": round(baseline_total, 2),
        "allocated_total_npr": round(float(optimized_budget.get("total") or 0.0), 2),
        "remaining_budget_npr": round(float(remaining_budget), 2),
        "upgrade_options": upgrade_options[:4],
        "cheaper_alternatives": cheaper_alternatives[:4],
    }


# Extract valid Nepal GPS coordinates of all scheduled attractions so hotels can be picked near daily stops
def _collect_planned_attraction_points(days: list[dict]) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = []
    for day in days or []:
        if not isinstance(day, dict):
            continue
        for item in day.get("items") or []:
            if not isinstance(item, dict):
                continue
            lat = _optional_float(item.get("latitude"))
            lon = _optional_float(item.get("longitude"))
            if lat is not None and lon is not None and is_within_nepal_bounds(lat, lon):
                points.append((lat, lon))
    return points


# Choose the best hotel option by balancing proximity to planned attractions, budget share, and hotel quality
def _select_best_accommodation(
    accommodation_options: list[dict],
    *,
    attraction_points: list[tuple[float, float]],
    dest_latitude: float,
    dest_longitude: float,
    user_budget: float,
    round_trip_transport_total: float,
    is_luxury: bool = False,
) -> dict:
    if len(accommodation_options) == 1:
        return accommodation_options[0]

    # Set target and maximum share of the total trip budget that accommodation should consume
    max_hotel_share = 0.48 if is_luxury else 0.42
    ideal_hotel_share = 0.38 if is_luxury else 0.30
    mid_range_night_cap = 10000.0 if is_luxury else 5000.0

    scored: list[tuple[dict, float, float, float]] = []
    for opt in accommodation_options:
        stay_total = float(opt.get("total_cost_npr") or opt.get("total_cost") or 0.0)
        night_price = float(opt.get("price_per_night_npr") or 0.0)
        star_rating = _optional_float(opt.get("star_rating")) or 0.0
        hotel_lat = _optional_float(opt.get("latitude"))
        hotel_lon = _optional_float(opt.get("longitude"))

        has_hotel_coords = (
            hotel_lat is not None
            and hotel_lon is not None
            and is_within_nepal_bounds(hotel_lat, hotel_lon)
        )
        dest_km = _optional_float(opt.get("distance_km"))
        if has_hotel_coords:
            computed_dest_km = haversine_km(hotel_lat, hotel_lon, dest_latitude, dest_longitude)
            if computed_dest_km is not None:
                dest_km = computed_dest_km
        if dest_km is None:
            dest_km = 12.0 if not has_hotel_coords else 5.0

        # Compute average distance from this hotel to all scheduled daily attractions
        if attraction_points and has_hotel_coords:
            dists = [
                haversine_km(hotel_lat, hotel_lon, alat, alon)
                for alat, alon in attraction_points
            ]
            valid_dists = [d for d in dists if d is not None]
            avg_attr_km = sum(valid_dists) / len(valid_dists) if valid_dists else dest_km
        else:
            avg_attr_km = dest_km

        opt["avg_distance_to_attractions_km"] = round(avg_attr_km, 2)
        combined_dist_km = 0.70 * avg_attr_km + 0.30 * dest_km
        proximity_score = 1.0 / (1.0 + combined_dist_km / 3.0)
        if not has_hotel_coords:
            proximity_score *= 0.65

        # Score how well the hotel's total stay cost fits within the user's trip budget
        budget_share = stay_total / max(1.0, float(user_budget))
        if budget_share <= ideal_hotel_share:
            budget_score = 1.0 - max(0.0, (ideal_hotel_share - budget_share) * 0.25)
        elif budget_share <= max_hotel_share:
            span = max(0.01, max_hotel_share - ideal_hotel_share)
            budget_score = 0.85 - 0.35 * ((budget_share - ideal_hotel_share) / span)
        else:
            budget_score = max(0.0, 0.35 - (budget_share - max_hotel_share) * 1.5)

        if not is_luxury:
            if night_price > mid_range_night_cap:
                budget_score *= 0.55
            if star_rating >= 4.5 and budget_share > 0.30:
                budget_score *= 0.75

        quality_score = float(opt.get("final_score") or 0.5)
        selection_score = (
            0.45 * proximity_score
            + 0.35 * budget_score
            + 0.20 * quality_score
        )
        scored.append((opt, selection_score, stay_total, combined_dist_km))

    # Tier 1: Prefer hotels within the target budget share that leave room for transport and daily expenses
    tier1 = [
        entry for entry in scored
        if entry[2] <= float(user_budget) * max_hotel_share
        and (entry[2] + round_trip_transport_total) <= float(user_budget) * 0.85
    ]
    if tier1:
        tier1.sort(key=lambda entry: (-entry[1], entry[3], entry[2]))
        return tier1[0][0]

    # Tier 2: Accept hotels costing under half of total budget, otherwise fall back to cheapest stay
    tier2 = [
        entry for entry in scored
        if entry[2] < float(user_budget) * 0.50
    ]
    if tier2:
        tier2.sort(key=lambda entry: (-entry[1], entry[2], entry[3]))
        return tier2[0][0]

    scored.sort(key=lambda entry: (entry[2], entry[3], -entry[1]))
    return scored[0][0]


_SHARED_RANKER: Optional[RecommendationRanker] = None
_SHARED_ACCOMMODATION_SERVICE: Optional[AccommodationService] = None
_SHARED_TRANSPORT_SERVICES: Dict[str, TransportationService] = {}


def _get_shared_ranker() -> RecommendationRanker:
    global _SHARED_RANKER
    if _SHARED_RANKER is None:
        _SHARED_RANKER = RecommendationRanker()
    return _SHARED_RANKER


def _get_shared_accommodation_service() -> AccommodationService:
    global _SHARED_ACCOMMODATION_SERVICE
    if _SHARED_ACCOMMODATION_SERVICE is None:
        _SHARED_ACCOMMODATION_SERVICE = AccommodationService()
    return _SHARED_ACCOMMODATION_SERVICE


def _get_shared_transport_service(fare_type: str = "normal") -> TransportationService:
    key = str(fare_type or "normal").strip().lower()
    if key not in _SHARED_TRANSPORT_SERVICES:
        _SHARED_TRANSPORT_SERVICES[key] = TransportationService(fare_type=fare_type)
    return _SHARED_TRANSPORT_SERVICES[key]


# Main itinerary service class that runs both the activity-only pipeline and the full end-to-end trip pipeline
class ItineraryService:

    # Initialize the itinerary service with an optional custom transportation service instance
    def __init__(
        self,
        transport_service: Optional[TransportationService] = None,
    ):
        self._custom_transport_service = transport_service is not None
        self.transport_service = (
            transport_service or _get_shared_transport_service("normal")
        )


    # Rank attractions for a destination, schedule them into daily slots, and optimize stop order with ItineraryGA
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

        # Step 1: Validate inputs and confirm destination belongs to Smart Trip AI's seven trained districts
        if not destination:
            raise ValueError("Destination is required.")

        if number_of_days <= 0:
            raise ValueError("number_of_days must be greater than 0.")

        ranker = _get_shared_ranker()
        destination_scope = validate_trained_destination(
            ranker,
            destination,
            latitude=user_latitude,
            longitude=user_longitude,
        )
        district_id = str(destination_scope.get("district_id") or "").strip().lower()
        # Snap user coordinates to the resolved destination hub when caller passed origin or out-of-district coords
        resolved_coords = destination_coordinates(ranker, destination_scope)
        if resolved_coords is not None:
            if not is_within_nepal_bounds(user_latitude, user_longitude):
                user_latitude, user_longitude = resolved_coords
            else:
                from services.district_boundaries import resolve_district_by_coordinates
                coord_hit = resolve_district_by_coordinates(user_latitude, user_longitude)
                coord_district_id = str((coord_hit or {}).get("district_id") or "").strip().lower()
                coord_dist = haversine_km(
                    user_latitude,
                    user_longitude,
                    resolved_coords[0],
                    resolved_coords[1],
                )
                if (
                    (district_id and coord_district_id and coord_district_id != district_id)
                    or (coord_dist is not None and coord_dist > 15.0)
                ):
                    user_latitude, user_longitude = resolved_coords
        req_dest_row = destination_scope.get("destination")
        req_dest_id = ""
        if req_dest_row is not None and hasattr(req_dest_row, "get"):
            req_dest_id = str(req_dest_row.get("destination_id") or "").strip().lower()
        is_core_dest = (
            bool(re.fullmatch(r"dest0(?:0[1-9]|[1-6]\d|7[01])", req_dest_id))
            and not bool(destination_scope.get("boundary_matched"))
        )
        base_attractions = (
            ranker.knn.attractions.iloc[:365].copy()
            if is_core_dest
            else ranker.knn.attractions.copy()
        )
        district_catalog = ranker.add_destination_metadata(base_attractions)
        district_catalog = district_catalog[
            district_catalog["district_id"].astype(str).str.strip().str.lower() == district_id
        ]

        # Step 2: Prepare search radii and daily time-window profiles for GreedyScheduler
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

        # Step 3: Search across interest profiles and radii to schedule as many valid attractions as possible
        interest_profiles = _interest_search_profiles(interests)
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
                    current_best_count = 0 if best_schedule is None else sum(
                        len(day.get("items") or []) for day in best_schedule.get("days", [])
                    )
                    for size in range(len(ranked), max(0, current_best_count), -1):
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

                    if scheduled_count >= len(ranked) and profile_index == 0 and radius_index == 0 and schedule_name == "standard":
                        break
                if best_schedule is not None and len(best_recommendations) >= effective_top_k and profile_index == 0 and radius_index == 0:
                    break
            if best_schedule is not None and len(best_recommendations) >= effective_top_k and profile_index == 0:
                break

        # Step 4: Best-effort fallback schedule if strict greedy time windows could not place remote mountain stops
        if best_schedule is None:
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
        scheduled_itinerary = _ensure_day_count(
            best_schedule,
            number_of_days,
        )

        # Step 5: Refine day-to-day route order and interest diversity using the Itinerary Genetic Algorithm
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
            except (ValueError, RuntimeError):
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
            optimized_itinerary = scheduled_itinerary

        return {
            "destination": destination,
            "district_id": district_id,
            "user_latitude": user_latitude,
            "user_longitude": user_longitude,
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
                "used": (
                    best_profile != list(interests)
                    or best_relaxation["schedule"] != "standard"
                    or best_relaxation["search_radius_km"] != max_distance_km
                    or best_relaxation.get("used_dataset_supplement", False)
                ),
                **best_relaxation,
            },
        }

    # Run the complete Smart Trip AI pipeline combining activities, transport, hotel stay, food, and budget GA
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
        travel_type: Optional[str] = None,
    ) -> Dict[str, Any]:

        # Step 1: Validate core trip parameters (origin, destination, travelers, days, and NPR budget)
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
        normalized_travel_type = str(travel_type).strip().lower() if travel_type else None

        # Step 2: Generate and optimize daily sightseeing activities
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
        user_latitude = float(activity_result.get("user_latitude", user_latitude))
        user_longitude = float(activity_result.get("user_longitude", user_longitude))

        # Step 3: Look up the best inter-city transportation route and fare
        transportation_service = (
            self.transport_service
            if self._custom_transport_service
            else _get_shared_transport_service(fare_type=fare_type)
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

        is_same_place = (
            TransportationService._normalize_location(origin)
            == TransportationService._normalize_location(destination)
        )
        one_way_fare = float(transportation_result.get("total_fare_npr") or 0.0)
        transport_total = one_way_fare * travelers
        round_trip_transport_total = 0.0 if is_same_place else one_way_fare * 2.0 * travelers

        # Step 4: Recommend hotels near the centroid of planned attractions and select the best fit
        planned_days = activity_result["optimized_itinerary"].get("days") or []
        attraction_points = _collect_planned_attraction_points(planned_days)
        if attraction_points:
            search_latitude = sum(p[0] for p in attraction_points) / len(attraction_points)
            search_longitude = sum(p[1] for p in attraction_points) / len(attraction_points)
        else:
            search_latitude, search_longitude = user_latitude, user_longitude

        is_luxury = normalized_travel_type in {"luxury", "premium", "resort"}
        spendable_after_transport = max(0.0, float(budget) - round_trip_transport_total)
        max_hotel_total = min(
            float(budget) * (0.48 if is_luxury else 0.40),
            spendable_after_transport * 0.55 if spendable_after_transport > 0 else float(budget) * 0.40,
        )
        budget_nightly_cap = max(800.0, max_hotel_total / max(1, rooms * nights))
        mid_range_ceiling = float(hotel_max_price_per_night) if is_luxury else min(float(hotel_max_price_per_night), 5000.0)
        effective_max_price_per_night = min(mid_range_ceiling, budget_nightly_cap)

        accommodation_service = _get_shared_accommodation_service()

        accommodation_result = accommodation_service.recommend(
            destination=destination,
            latitude=search_latitude,
            longitude=search_longitude,
            travelers=travelers,
            nights=nights,
            max_price_npr=effective_max_price_per_night,
            top_k=80,
            max_distance_km=max_distance_km,
        )

        if not accommodation_result and effective_max_price_per_night < float(hotel_max_price_per_night):
            accommodation_result = accommodation_service.recommend(
                destination=destination,
                latitude=search_latitude,
                longitude=search_longitude,
                travelers=travelers,
                nights=nights,
                max_price_npr=hotel_max_price_per_night,
                top_k=80,
                max_distance_km=max_distance_km,
            )

        if not accommodation_result:
            raise RuntimeError(
                f"No accommodation found for {destination}."
            )

        if isinstance(accommodation_result, list):
            if not accommodation_result:
                raise RuntimeError(
                    f"No accommodation found for {destination}."
                )
            accommodation_options = accommodation_result
        else:
            accommodation_options = [accommodation_result]

        selected_accommodation = _select_best_accommodation(
            accommodation_options,
            attraction_points=attraction_points,
            dest_latitude=user_latitude,
            dest_longitude=user_longitude,
            user_budget=float(budget),
            round_trip_transport_total=round_trip_transport_total,
            is_luxury=is_luxury,
        )
        sel_lat = _optional_float(selected_accommodation.get("latitude"))
        sel_lon = _optional_float(selected_accommodation.get("longitude"))
        if sel_lat is None or sel_lon is None or not is_within_nepal_bounds(sel_lat, sel_lon):
            selected_accommodation["latitude"] = round(float(search_latitude) + 0.0014, 6)
            selected_accommodation["longitude"] = round(float(search_longitude) - 0.0014, 6)
            selected_accommodation["coordinates_estimated"] = True

        # Step 5: Assign realistic attraction fees and run BudgetGA to allocate spending across categories
        budget_tolerance = min(5000.0, max(500.0, float(budget) * 0.15))
        soft_budget_limit = float(budget) + budget_tolerance
        fixed_costs = (
            float(selected_accommodation.get("total_cost_npr") or selected_accommodation.get("total_cost") or 0.0)
            + transport_total
        )
        optimizer_budget = max(float(budget), fixed_costs)

        ranker = _get_shared_ranker()
        district_id = str(activity_result.get("district_id") or "").strip().lower()
        if not district_id:
            resolved_dest = validate_trained_destination(ranker, destination)
            district_id = str(resolved_dest.get("district_id") or "").strip().lower()

        _assign_attraction_costs(
            days=activity_result["optimized_itinerary"].get("days") or [],
            recommendations=activity_result.get("recommendations") or [],
            ranker=ranker,
            district_id=district_id,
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

        # Step 6: Compute remaining budget, local food recommendations, and upgrade/saving tips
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

        local_foods = _recommend_local_foods(
            ranker=ranker,
            district_id=district_id,
            destination=destination,
        )

        budget_recommendations = _build_budget_recommendations(
            ranker=ranker,
            district_id=district_id,
            destination=destination,
            user_budget=float(budget),
            baseline_budget=budget_result.get("baseline_budget") or {},
            optimized_budget=budget_result.get("optimized_budget") or {},
            remaining_budget=requested_remaining,
            travelers=travelers,
            selected_accommodation=selected_accommodation,
            accommodation_options=accommodation_options,
            local_foods=local_foods,
        )
        budget_result["budget_recommendations"] = budget_recommendations

        # Step 7: Assemble the final itinerary response payload with data source provenance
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
        if normalized_travel_type:
            final_itinerary["travel_type"] = normalized_travel_type
        final_itinerary["budget_flexibility"] = budget_flexibility
        final_itinerary["budget_recommendations"] = budget_recommendations

        final_itinerary["transportation"] = transportation_result
        final_itinerary["accommodation"] = selected_accommodation
        final_itinerary["local_foods"] = local_foods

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
            "local_foods": "smarttrip_food_dataset",
            "budget_optimization": "genetic_algorithm",
        }

        input_summary = {
            "origin": origin,
            "destination": destination,
            "interests": interests,
            "season": season,
            "number_of_days": number_of_days,
            "travelers": travelers,
            "budget_npr": budget,
            "rooms": rooms,
        }
        if normalized_travel_type:
            input_summary["travel_type"] = normalized_travel_type

        return {
            "input": input_summary,
            "transportation": transportation_result,
            "accommodation": selected_accommodation,
            "local_foods": local_foods,
            "activities": activity_result,
            "budget_optimization": budget_result,
            "budget_recommendations": budget_recommendations,
            "final_itinerary": final_itinerary,
            "sources": sources,
        }
