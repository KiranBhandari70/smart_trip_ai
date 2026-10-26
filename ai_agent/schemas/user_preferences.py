"""Validated trip preferences accepted by recommendation components."""

from typing import List, Optional
from pydantic import BaseModel, Field


class UserPreferences(BaseModel):
    interests: List[str] = Field(min_items=1)
    destination: Optional[str] = None
    season: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    max_distance_km: float = Field(default=50, gt=0)
    preferred_duration_hours: Optional[float] = Field(default=None, gt=0)
    top_k: int = Field(default=10, ge=1, le=100)
