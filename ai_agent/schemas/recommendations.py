"""Structured recommendation response schemas."""

from typing import List, Optional
from pydantic import BaseModel, Field


class AttractionRecommendation(BaseModel):
    attraction_id: str
    attraction_name: str
    destination_name: Optional[str] = None
    district_name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    score: float = Field(ge=0, le=1)
    distance_km: Optional[float] = Field(default=None, ge=0)
    matched_interests: List[str] = Field(default_factory=list)


class RecommendationResponse(BaseModel):
    destination: Optional[str] = None
    recommendations: List[AttractionRecommendation] = Field(default_factory=list)
