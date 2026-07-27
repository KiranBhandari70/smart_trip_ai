from services.vectorSearchService import semantic_search
from services.osmService import fetch_nearby_pois
from services.weatherService import fetch_weather
import asyncio

async def retrieve_context(query, preferences=None, limit=5):
    """
    Production RAG: Cities/Hotels/Restaurants from Vector DB + Attractions from Live OSM.
    """
    city_name = preferences.get("destination")
    lat = preferences.get("lat")
    lon = preferences.get("lon")

    # Filter for Hotels and Restaurants within the specific city
    city_filter = {"city": {"$eq": city_name}} if city_name else None

    # Run tasks concurrently. 
    # Removed "attractions" from semantic search to save index space.
    tasks = [
        semantic_search("hotels", "comfortable stay", filters=city_filter, limit=3),
        semantic_search("restaurants", preferences.get("interests", ["food"])[0], filters=city_filter, limit=3),
        fetch_weather(lat, lon) if lat else asyncio.sleep(0, result=None),
        fetch_nearby_pois(lat, lon) if lat else asyncio.sleep(0, result=[])
    ]

    results = await asyncio.gather(*tasks)
    
    db_hotels = results[0]
    db_restaurants = results[1]
    weather = results[2]
    osm_attractions = results[3]

    # Combine into context
    context = {
        "weather": weather,
        "lodging_options": db_hotels,
        "dining_options": db_restaurants,
        "recommended_places": []
    }

    # Populate attractions only from OSM (Live & Accurate)
    for poi in osm_attractions:
        context["recommended_places"].append({
            "name": poi.get("name"), 
            "type": poi.get("type"),
            "lat": poi.get("lat"),
            "lon": poi.get("lon"),
            "source": "live_map"
        })

    return context
