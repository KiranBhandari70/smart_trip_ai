"""Shared paths and environment-backed configuration for the AI agent."""

from dataclasses import dataclass
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR.parent / "backend" / ".env", override=False)
except ImportError:
    pass

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
ACCOMMODATION_DATA_DIR = DATA_DIR / "accommodation"


@dataclass(frozen=True)
class Settings:
    """Runtime settings; secrets are read from the process environment."""

    host: str = os.getenv("AI_AGENT_HOST", "127.0.0.1")
    port: int = int(os.getenv("AI_AGENT_PORT", "8001"))
    google_routes_api_key: str | None = os.getenv("GOOGLE_MAPS_API_KEY")
    booking_api_key: str | None = os.getenv("BOOKING_API_KEY")
    booking_affiliate_id: str | None = os.getenv("BOOKING_AFFILIATE_ID")


settings = Settings()
