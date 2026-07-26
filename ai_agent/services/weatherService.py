import httpx
import os

async def fetch_weather(lat, lon):
    """
    Phase 12: Real-time weather influence.
    """
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        return None
        
    url = "https://api.openweathermap.org/data/2.5/weather"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params={
                "lat": lat,
                "lon": lon,
                "appid": api_key,
                "units": "metric"
            })
            
            if response.status_code != 200:
                return None
                
            data = response.json()
            return {
                "condition": data["weather"][0]["main"],
                "temp": data["main"]["temp"],
                "description": data["weather"][0]["description"]
            }
    except Exception:
        return None
