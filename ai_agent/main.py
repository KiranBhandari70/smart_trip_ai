from fastapi import FastAPI, Body, HTTPException
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import json
import os
import uvicorn
import httpx
from google import genai
from services.ragService import retrieve_context
from services.embeddingService import generate_all_embeddings
from services.optimizer import optimize_itinerary, estimate_budget_breakdown
from config.database import (connect_to_mongo, close_mongo_connection)

# Load environment variables from .env
load_dotenv()

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set in the environment")

# Initialize Gemini Client
client = genai.Client(api_key=GEMINI_API_KEY)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Starting Smart Trip AI Agent...")
    await connect_to_mongo()
    yield
    await close_mongo_connection()
    print("🛑 Smart Trip AI Agent stopped.")

app = FastAPI(
    title="Smart Trip AI - AI Agent",
    description="Intelligent Travel Planner Agent with RAG and Multi-Model Fallback",
    lifespan=lifespan
)

@app.get("/")
async def root():
    return {"message": "Smart Trip AI Agent is Online"}

@app.post("/retrieve-context")
async def retrieve_rag_context(data: dict = Body(...)):
    """
    RAG Context Retrieval: Combines Vector DB, OSM, and Weather.
    """
    try:
        query = data.get("query", "")
        preferences = data.get("preferences", {})
        
        if not query:
            destination = preferences.get("destination", "Nepal")
            interests = preferences.get("interests", [])
            interest_str = ", ".join([str(i) for i in interests]) if interests else "sightseeing"
            query = f"Trip to {destination}. Interests: {interest_str}"

        context = await retrieve_context(query, preferences=preferences)
        return {
            "success": True,
            "query": query,
            "context": context
        }
    except Exception as e:
        print(f"❌ Error in retrieve-context: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "context": {"recommended_places": [], "weather": {}, "lodging_options": [], "dining_options": []}
        }

@app.post("/generate-itinerary")
async def process_itinerary(data: dict = Body(...)):
    """
    Production Orchestrator with Multi-Model Fallback (Gemini -> Groq)
    """
    try:
        preferences = data.get("preferences", {})
        context = data.get("context", {})
        
        destination = str(preferences.get("destination", "Kathmandu"))
        interests = preferences.get("interests", [])
        if not isinstance(interests, list): interests = []
        
        # 1.1 Robust Data Extraction
        try:
            duration_raw = preferences.get("duration") or preferences.get("days")
            if isinstance(duration_raw, dict):
                duration = int(duration_raw.get("value", 3))
            else:
                duration = int(duration_raw) if duration_raw else 3
        except:
            duration = 3
            
        try:
            budget_raw = preferences.get("budget")
            if isinstance(budget_raw, dict):
                budget = int(budget_raw.get("amount", 50000))
            else:
                budget = int(budget_raw) if budget_raw else 50000
        except:
            budget = 50000

        # 1.2 RAG FALLBACK
        if not context or not context.get("recommended_places"):
            print(f"🔄 Running fallback retrieval for {destination}...")
            interests = preferences.get("interests", [])
            if not isinstance(interests, list):
                interests = [interests] if interests else []
            interest_str = ", ".join([str(i) for i in interests]) if interests else "sightseeing"
            query = f"Trip to {destination}. Interests: {interest_str}"
            try:
                context = await retrieve_context(query, preferences=preferences)
            except Exception as e:
                print(f"⚠️ RAG Fallback Error: {e}")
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

        # 5. GENERATION PROMPT (Strict Schema for both Gemini and Groq)
        prompt = f"""
You are a Professional Travel Planner. Create a detailed, personalized {duration}-day travel itinerary for {destination}.
Interests: {interests}
Budget: {budget} NPR

CONTEXT:
- Weather: {json.dumps(weather, default=str)}
- Budget Breakdown: {json.dumps(budget_math, default=str)}
- Suggested Hotels: {json.dumps(hotels, default=str)}
- Suggested Restaurants: {json.dumps(restaurants, default=str)}
- Activity Clusters: {json.dumps(itinerary_structure, default=str)}

REQUIREMENTS:
1. Return ONLY valid JSON.
2. Every day from 1 to {duration} MUST be included in the 'days' array.
3. For each day, use the places provided in 'Activity Clusters' to create a realistic schedule.
4. Include travel time and distance between activities in the 'travelInfo' field.
5. Provide a summary that includes a realistic travel advice based on the budget.

JSON SCHEMA:
{{
    "title": "A catchy title",
    "summary": "Short professional overview",
    "estimatedBudget": {budget},
    "budgetBreakdown": {{
        "accommodation": "NPR ...",
        "food": "NPR ...",
        "transport": "NPR ...",
        "activities": "NPR ..."
    }},
    "days": [
        {{
            "day": 1,
            "activities": [
                {{
                    "startTime": "HH:MM AM/PM",
                    "title": "Activity name",
                    "description": "Engaging 1-2 sentence description",
                    "location": "Area name",
                    "estimatedCost": 0,
                    "travelInfo": "Distance/Time from previous spot (e.g. 2km, 10m)"
                }}
            ]
        }}
    ]
}}
"""
        
        # 6. TRY GEMINI (PRIMARY)
        try:
            print(f"🚀 Calling Gemini (Primary) for: {destination}")
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            
            if not response or not response.text:
                raise ValueError("Gemini returned empty text")
                
            itinerary_data = json.loads(extract_json_text(response.text))
            
            if not validate_itinerary(itinerary_data):
                raise ValueError("Gemini JSON missing mandatory fields")

            print("✅ Gemini Generation Successful")
            return {"success": True, "data": itinerary_data}
            
        except Exception as e:
            print(f"⚠️ Gemini Primary Failed: {str(e)}. Attempting Groq Fallback...")
            
            # 7. TRY GROQ (SECONDARY FALLBACK)
            if GROQ_API_KEY:
                print(f"🔄 Attempting Groq Fallback (Llama 3.3 70B)...")
                try:
                    async with httpx.AsyncClient() as httpx_client:
                        groq_res = await httpx_client.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                            json={
                                "model": "llama-3.3-70b-versatile",
                                "messages": [
                                    {"role": "system", "content": "You are a professional travel planner. You MUST return ONLY valid JSON matching the requested schema. No conversation, no explanations."},
                                    {"role": "user", "content": prompt}
                                ],
                                "temperature": 0.1,
                                "response_format": {"type": "json_object"}
                            },
                            timeout=60.0
                        )
                        
                        groq_res.raise_for_status()
                        itinerary_text = groq_res.json()["choices"][0]["message"]["content"]
                        itinerary_data = json.loads(extract_json_text(itinerary_text))
                        
                        if not validate_itinerary(itinerary_data):
                            raise ValueError("Groq JSON missing mandatory fields")

                        print("✅ Groq Fallback Successful")
                        return {"success": True, "data": itinerary_data}
                except Exception as groq_e:
                    print(f"❌ Groq Fallback failed: {str(groq_e)}")
            else:
                print("❌ Groq Fallback skipped: GROQ_API_KEY not set")
            
            raise HTTPException(status_code=500, detail="Could not generate a valid itinerary with any AI model.")


    except Exception as e:
        print(f"❌ Orchestrator Critical Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

def extract_json_text(text):
    if not text:
        raise ValueError("Empty response text")
    
    # Remove markdown code blocks if present
    text = text.replace("```json", "").replace("```", "").strip()
    
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No valid JSON object found in response")
    return text[start:end + 1]

def validate_itinerary(itinerary):
    """Ensure the itinerary has the mandatory fields for the frontend."""
    required = ["title", "summary", "days"]
    for field in required:
        if field not in itinerary or not itinerary[field]:
            return False
    if not isinstance(itinerary["days"], list) or len(itinerary["days"]) == 0:
        return False
    return True

@app.post("/run-embeddings")
async def trigger_embeddings():
    try:
        await generate_all_embeddings()
        return {"success": True, "message": "Global Vector DB Updated"}
    except Exception as e:
        print(f"Embedding Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
