# Central configuration module for the Smart Trip AI Python service.
# It sets up folder paths for travel datasets and reads server and API settings from environment variables.

from dataclasses import dataclass
import os
from pathlib import Path

# Locate the root ai_agent folder where this config file lives.
BASE_DIR = Path(__file__).resolve().parent

# Try loading environment variables from the shared backend .env file if python-dotenv is installed.
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR.parent / "backend" / ".env", override=False)
except ImportError:
    # Skip silently if python-dotenv is not installed and rely on existing system environment variables.
    pass

# Define standard directory paths for raw, processed, and accommodation datasets.
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
ACCOMMODATION_DATA_DIR = DATA_DIR / "accommodation"


# Immutable data class that holds host, port, and Google Maps API key settings for the AI service.
@dataclass(frozen=True)
class Settings:

    # Read the HTTP server host address, defaulting to 0.0.0.0 so cloud hosts like Render can bind externally.
    host: str = (os.getenv("AI_AGENT_HOST") or "0.0.0.0").strip()
    # Read the HTTP server port number from AI_AGENT_PORT or cloud PORT, defaulting to 8001.
    port: int = int((os.getenv("AI_AGENT_PORT") or os.getenv("PORT") or "8001").strip())
    # Read the optional Google Maps API key used for external route calculations.
    google_routes_api_key: str | None = os.getenv("GOOGLE_MAPS_API_KEY")


# Create one shared settings instance that other modules can import directly.
settings = Settings()
