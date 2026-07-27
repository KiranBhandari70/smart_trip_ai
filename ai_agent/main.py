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
client = genai.Client(api_key=GEMINI_API_KEY)

# FastAPI lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting Smart Trip AI Agent...")
    await connect_to_mongo()
    print("MongoDB connected")
    yield
    print("Shutting down Smart Trip AI Agent...")
    await close_mongo_connection()
    print("MongoDB connection closed")

# FastAPI application
app = FastAPI(
    title="Smart Trip AI - Production Agent",
    lifespan=lifespan
)

@app.post("/generate-itinerary")
async def process_itinerary(data: dict = Body(...)):
    """
    Production Orchestrator:
    1. Retrieve relevant travel data using RAG
    2. Optimize places based on distance and duration
    3. Estimate trip budget
    4. Generate final itinerary using Gemini
    """
    try:
        # 1. GET USER PREFERENCES
        preferences = data.get("preferences", {})
        destination = preferences.get(
            "destination",
            "Kathmandu"
        )
        interests = preferences.get(
            "interests",
            []
        )
        duration = preferences.get(
            "duration",
            3
        )
        budget = preferences.get(
            "budget",
            50000
        )

        # 2. RAG RETRIEVAL

        query = (
            f"Trip to {destination}. "
            f"Interests: {', '.join(interests)}"
        )
        context = await retrieve_context(
            query,
            preferences=preferences
        )

        # 3. GET RECOMMENDED PLACES

        places = context.get(
            "recommended_places",
            []
        )

        # 4. OPTIMIZATION

        itinerary_structure = optimize_itinerary(
            places,
            duration
        )
        
        # 5. BUDGET ESTIMATION
        budget_math = estimate_budget_breakdown(
            budget,
            duration
        )

        # 6. CREATE GEMINI PROMPT
        prompt = f"""
You are an expert AI Travel Planner.
Create a realistic, personalized {duration}-day travel itinerary.
User Preferences:
- Destination: {destination}
- Interests: {interests}
- Duration: {duration} days
- Budget: {budget}

Weather Context:
{json.dumps(context.get("weather", {}), indent=2)}

Budget Breakdown:
{json.dumps(budget_math, indent=2)}

Optimized Activities:
{json.dumps(itinerary_structure, indent=2)}

Retrieved Travel Context:
{json.dumps(context, indent=2)}

Return ONLY valid JSON.
Required JSON structure:
{{
    "title": "Trip Title",
    "summary": "Short overview of the trip",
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
        # 7. GENERATE ITINERARY WITH GEMINI
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        
        # 8. EXTRACT JSON
        clean_text = response.text.strip()

        # Remove Markdown code fences if Gemini adds them
        clean_text = (
            clean_text
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )
        start = clean_text.find("{")
        end = clean_text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError(
                "Gemini did not return valid JSON"
            )
        json_text = clean_text[
            start:end + 1
        ]
        itinerary = json.loads(json_text)
        return {
            "success": True,
            "data": itinerary
        }
    except Exception as e:
        print(
            f"Orchestrator Error: {str(e)}"
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate itinerary: {str(e)}"
        )

@app.post("/run-embeddings")
async def trigger_embeddings():
    try:
        await generate_all_embeddings()
        return {
            "success": True,
            "message": "Global Vector DB Updated"
        }
    except Exception as e:
        print(
            f"Embedding Error: {str(e)}"
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate embeddings: {str(e)}"
        )

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000
    )