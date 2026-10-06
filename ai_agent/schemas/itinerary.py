from typing import List, Optional
from pydantic import BaseModel, Field


class ItineraryActivity(BaseModel):
    name: str
    category: Optional[str] = None
    description: Optional[str] = None
    duration_hours: float = 0.0
    estimated_cost_npr: float = 0.0


class ItineraryDay(BaseModel):
    day: int
    date: Optional[str] = None
    location: str
    activities: List[ItineraryActivity] = Field(default_factory=list)
    transportation: List[dict] = Field(default_factory=list)
    accommodation: Optional[dict] = None
    estimated_day_cost_npr: float = 0.0


class Itinerary(BaseModel):
    destination: str
    duration_days: int
    travelers: int
    budget_npr: float

    days: List[ItineraryDay] = Field(default_factory=list)

    total_transport_cost_npr: float = 0.0
    total_accommodation_cost_npr: float = 0.0
    total_food_cost_npr: float = 0.0
    total_activity_cost_npr: float = 0.0
    total_cost_npr: float = 0.0