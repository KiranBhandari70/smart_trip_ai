from fastapi import FastAPI, Body, HTTPException
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import json
import os
import uvicorn
from google import genai
from services.ragService import retrieve_context
from services.embeddingService import generate_all_embeddings
from services.optimizer import optimize_itinerary, estimate_budget_breakdown
from config.database import (connect_to_mongo, close_mongo_connection)

# Load environment variables from .env
load_dotenv()

# Gemini Client
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set in the environment")

# We use the genai client from the new google-genai package
client = genai.Client(api_key=GEMINI_API_KEY)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    print("🚀 Starting Smart Trip AI Agent...")
    await connect_to_mongo()
    yield
    # Shutdown logic
    await close_mongo_connection()
    print("🛑 Smart Trip AI Agent stopped.")

app = FastAPI(
    title="Smart Trip AI - AI Agent",
    description="Intelligent Travel Planner Agent with RAG and Optimization",
    lifespan=lifespan
)

@app.get("/")
async def root():
    return {"message": "Smart Trip AI Agent is Online"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/run-embeddings")
async def trigger_embeddings():
    """
    Manually trigger embedding generation for all core collections.
    """
    try:
        await generate_all_embeddings()
        return {"success": True, "message": "Global Vector DB Updated"}
    except Exception as e:
        print(f"Embedding Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate embeddings: {str(e)}")

@app.post("/retrieve-context")
async def retrieve_rag_context(data: dict = Body(...)):
    """
    Retrieve hybrid context from Vector DB (Hotels, Restaurants, Cities) and live OSM/Weather.
    """
    try:
        query = data.get("query", "")
        preferences = data.get("preferences", {})
        
        if not query:
            destination = preferences.get("destination", "Nepal")
            interests = preferences.get("interests", [])
            query = f"Trip to {destination}. Interests: {', '.join(interests)}"

        context = await retrieve_context(query, preferences=preferences)
        return {
            "success": True,
            "query": query,
            "context": context
        }
    except Exception as e:
        print(f"Error in retrieve-context: {str(e)}")
        # We return success=False but not a 500 to keep the Node.js side from crashing
        return {
            "success": False,
            "error": str(e),
            "context": {"recommended_places": [], "weather": {}, "lodging_options": [], "dining_options": []}
        }

@app.post("/generate-itinerary")
async def process_itinerary(data: dict = Body(...)):
    """
    Production Orchestrator:
    1. Retrieve relevant travel data using RAG (if not provided)
    2. Optimize places based on distance and duration (K-Means + Haversine)
    3. Estimate trip budget (Pandas)
    4. Generate final itinerary using Gemini
    """
    try:
        preferences = data.get("preferences", {})
        context = data.get("context", {})
        
        destination = str(preferences.get("destination", "Kathmandu"))
        
        # 1.1 Robust Data Extraction (Handle nested or flat inputs)
        duration = 3
        duration_raw = preferences.get("duration") or preferences.get("days")
        if isinstance(duration_raw, dict):
            duration = int(duration_raw.get("value", 3))
        elif duration_raw is not None:
            try:
                duration = int(duration_raw)
            except (ValueError, TypeError):
                duration = 3
        
        budget = 50000
        budget_raw = preferences.get("budget")
        if isinstance(budget_raw, dict):
            budget = int(budget_raw.get("amount", 50000))
        elif budget_raw is not None:
            try:
                budget = int(budget_raw)
            except (ValueError, TypeError):
                budget = 50000

        # 1.2 RAG FALLBACK (if context is empty or missing places)
        if not context or not context.get("recommended_places"):
            print(f"Running fallback retrieval for {destination}...")
            interests = preferences.get("interests", [])
            if not isinstance(interests, list):
                interests = [interests] if interests else []
            interest_str = ", ".join(map(str, interests)) if interests else "sightseeing"
            query = f"Trip to {destination}. Interests: {interest_str}"
            try:
                context = await retrieve_context(query, preferences=preferences)
            except Exception as e:
                print(f"RAG Fallback Error: {e}")
                context = {"recommended_places": [], "weather": {}, "lodging_options": [], "dining_options": []}

        # 2. DATA PREPARATION
        places = context.get("recommended_places", [])
        weather = context.get("weather", {})
        hotels = context.get("lodging_options", [])
        restaurants = context.get("dining_options", [])

        # 3. OPTIMIZATION
        itinerary_structure = optimize_itinerary(places, duration)
        
        # 4. BUDGET ESTIMATION
        budget_math = estimate_budget_breakdown(budget, duration)

        # 5. GENERATION
        prompt = f"""
You are an expert AI Travel Planner. Create a realistic, personalized {duration}-day travel itinerary for {destination}.

User Style: {preferences.get('travelType', 'Standard')}
Interests: {preferences.get('interests', [])}
Budget: {budget} NPR

Real-time Context:
- Weather: {json.dumps(weather)}
- Budget Breakdown: {json.dumps(budget_math)}
- Suggested Hotels: {json.dumps(hotels)}
- Suggested Restaurants: {json.dumps(restaurants)}
- Clustered Activities: {json.dumps(itinerary_structure)}

Guidelines:
1. Distribute activities logically across {duration} days.
2. Use the provided activities, hotels, and restaurants as primary suggestions.
3. If data is missing, use your internal knowledge to provide high-quality alternatives for {destination}.
4. Return ONLY valid JSON.

Output Schema:
{{
    "title": "Trip Title",
    "summary": "Short overview",
    "estimatedBudget": {budget},
    "days": [
        {{
            "day": 1,
            "activities": [
                {{
                    "startTime": "09:00 AM",
                    "title": "Activity Name",
                    "description": "Engaging description"
                }}
            ]
        }}
    ]
}}
"""
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt
        )

        
        clean_text = response.text.strip()
        start = clean_text.find("{")
        end = clean_text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError("Gemini failed to return valid JSON context")
            
        itinerary = json.loads(clean_text[start:end + 1])
        return {
            "success": True,
            "data": itinerary
        }

    except Exception as e:
        print(f"Orchestrator Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
