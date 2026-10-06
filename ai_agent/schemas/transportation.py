from typing import List
from pydantic import BaseModel, Field


class TransportLegSchema(BaseModel):
    origin: str
    destination: str
    distance_km: float
    fare_npr: float
    fare_type: str
    transport_type: str = "bus"
    source_type: str = "dotm_official_fare"


class TransportationOption(BaseModel):
    rank: int
    transport_type: str
    source_type: str
    fare_type: str
    origin: str
    destination: str
    locations: List[str]
    total_legs: int
    total_distance_km: float
    total_fare_npr: float
    score: float
    legs: List[TransportLegSchema]