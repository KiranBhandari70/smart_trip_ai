"""Application facade for destination-aware attraction recommendations."""

from typing import Optional
from models.recommendation.recommendation_ranker import RecommendationRanker
from schemas.user_preferences import UserPreferences


class RecommendationService:
    def __init__(self, ranker: Optional[RecommendationRanker] = None):
        self.ranker = ranker or RecommendationRanker()

    def recommend(self, interests, destination=None, season=None, latitude=None,
                   longitude=None, max_distance_km=50.0,
                   preferred_duration_hours=None, top_k=10):
        if isinstance(interests, UserPreferences):
            preferences = interests
            interests = preferences.interests
            destination = preferences.destination
            season = preferences.season
            latitude, longitude = preferences.latitude, preferences.longitude
            max_distance_km = preferences.max_distance_km
            preferred_duration_hours = preferences.preferred_duration_hours
            top_k = preferences.top_k
        if not interests:
            raise ValueError("At least one travel interest is required.")
        if (latitude is None) != (longitude is None):
            raise ValueError("Latitude and longitude must be supplied together.")
        return self.ranker.rank(
            interests=interests, destination=destination, season=season,
            user_latitude=latitude, user_longitude=longitude,
            max_distance_km=max_distance_km,
            preferred_duration_hours=preferred_duration_hours, top_k=top_k,
        )
