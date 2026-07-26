from fastapi import FastAPI, Body, HTTPException
from contextlib import asynccontextmanager
from services.ragService import retrieve_context
from services.embeddingService import generate_all_embeddings
from config.database import connect_to_mongo, close_mongo_connection, get_db
import uvicorn
import os

@asynccontextmanager
async def lifespan(app: FastAPI):
    # This runs when the server starts
    try:
        await connect_to_mongo()
        yield
    finally:
        # This runs when the server stops
        await close_mongo_connection()

app = FastAPI(title="Smart Trip AI - Python Agent", lifespan=lifespan)

@app.get("/")
async def root():
    return {"message": "Smart Trip AI Agent is Online"}

@app.get("/health")
async def health_check():
    db = get_db()
    return {
        "status": "healthy", 
        "database": "connected" if db is not None else "disconnected"
    }

@app.post("/run-embeddings")
async def trigger_embeddings():
    """
    Manually run Phase 6/7
    """
    try:
        await generate_all_embeddings()
        return {"success": True, "message": "Embeddings processed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/retrieve-context")
async def retrieve_rag_context(data: dict = Body(...)):
    """
    Phase 9, 10, 11, 12 test endpoint
    """
    query = data.get("query", "")
    preferences = data.get("preferences", {})
    
    # Validation
    if not query:
        raise HTTPException(status_code=400, detail="Query is required")

    try:
        context = await retrieve_context(query, preferences=preferences)
        return {
            "success": True,
            "query": query,
            "context": context
        }
    except Exception as e:
        print(f"Error in retrieve-context: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Note: Use 0.0.0.0 to allow connections from other devices (like your phone)
    uvicorn.run(app, host="192.168.1.22", port=8000)
