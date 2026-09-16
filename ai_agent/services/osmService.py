import httpx

async def fetch_nearby_pois(lat, lon, radius=5000):
    """
    Phase 11: Real-world geographic POI integration.
    Fetches attractions from OpenStreetMap using the Overpass API.
    """
    overpass_url = "https://overpass-api.de/api/interpreter"
    
    # Query for tourism, historic, and leisure spots
    query = f"""
    [out:json][timeout:25];
    (
      node["tourism"](around:{radius},{lat},{lon});
      way["tourism"](around:{radius},{lat},{lon});
      node["historic"](around:{radius},{lat},{lon});
      node["leisure"="viewpoint"](around:{radius},{lat},{lon});
    );
    out center;
    """
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(overpass_url, params={'data': query}, timeout=30.0)
            
            if response.status_code != 200:
                return []
                
            data = response.json()
            elements = data.get("elements", [])
            
            pois = []
            for el in elements:
                tags = el.get("tags", {})
                name = tags.get("name")
                if not name: continue
                
                pois.append({
                    "name": name,
                    "type": tags.get("tourism") or tags.get("historic") or "POI",
                    "lat": el.get("lat") or el.get("center", {}).get("lat"),
                    "lon": el.get("lon") or el.get("center", {}).get("lon"),
                    "source": "osm_live"
                })
            
            return pois
    except Exception as e:
        print(f"OSM API Error: {e}")
        return []
