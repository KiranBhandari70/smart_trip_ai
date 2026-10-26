"""Typed accommodation recommendation and price provenance."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AccommodationOption(BaseModel):
    hotel_id: Optional[str] = None
    hotel_name: str
    city: Optional[str] = None
    room_type: Optional[str] = None
    rooms: int = Field(default=1, ge=1)
    nightly_price_npr: Optional[float] = Field(default=None, ge=0)
    total_price_npr: Optional[float] = Field(default=None, ge=0)
    price_source: Optional[str] = None
    amenities: List[str] = Field(default_factory=list)
    details: Dict[str, Any] = Field(default_factory=dict)
