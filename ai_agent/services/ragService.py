from services.vectorSearchService import semantic_search
from services.osmService import fetch_nearby_pois
from services.weatherService import fetch_weather

async def retrieve_context(query, preferences=None, limit=5):
    """
    Phase 11 & 12: Hybrid Retrieval Orchestration.
    Merges MongoDB Vector knowledge with live OSM data and weather context.
    """
    # 1. Structured filtering parameters
    country = preferences.get("country") if preferences else None
    travel_type = preferences.get("travelType") if preferences else None
    lat = preferences.get("lat")
    lon = preferences.get("lon")

    # 2. Semantic Search (Static Knowledge)
    mongodb_attractions = await semantic_search(
        query=query,
        country=country,
        attr_type=travel_type,
        limit=limit
    )

    # 3. Live External Data (Live Context)
    live_pois = []
    weather = None
    
    if lat and lon:
        # Fetch live data concurrently for speed
        import asyncio
        live_pois, weather = await asyncio.gather(
            fetch_nearby_pois(lat, lon, radius=5000),
            fetch_weather(lat, lon)
        )

    # 4. Merging and Formatting the context for the LLM
    context = {
        "weather": weather,
        "recommended_places": []
    }

    # Add items from Vector DB
    for attr in mongodb_attractions:
        context["recommended_places"].append({
            "source": "knowledge_base",
            "name": attr.get("destinationName"),
            "info": f"{attr.get('type')} in {attr.get('country')}"
        })

    # Add items from OSM
    for poi in live_pois:
        context["recommended_places"].append({
            "source": "live_map",
            "name": poi.get("name"),
            "info": poi.get("type")
        })

    return context
