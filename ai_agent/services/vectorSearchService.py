from sentence_transformers import SentenceTransformer
from config.database import get_db

model = SentenceTransformer("BAAI/bge-small-en-v1.5")

async def semantic_search(collection_name, query, filters=None, limit=5):
    """
    Unified Semantic Search for any collection (attractions, hotels, restaurants, etc.)
    """
    db = get_db()
    if db is None: return []

    query_vector = model.encode(query, normalize_embeddings=True).tolist()

    search_params = {
        "index": "vector_index",
        "path": "embedding",
        "queryVector": query_vector,
        "numCandidates": 100,
        "limit": limit
    }

    # Apply metadata filters if provided (e.g. searching only in "Pokhara")
    if filters:
        search_params["filter"] = filters

    pipeline = [
        {"$vectorSearch": search_params},
        {
            "$project": {
                "_id": 0,
                "embedding": 0,  # Don't return the huge vector to save bandwidth
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ]
    
    # We want the original fields, but Projecting 1 on everything else is messy, 
    # so we just exclude the embedding.
    try:
        cursor = db[collection_name].aggregate(pipeline)
        return await cursor.to_list(length=limit)
    except Exception as e:
        if "Path 'city' needs to be indexed as filter" in str(e):
            print("⚠️ ERROR: You must add 'city' as a filter field in your MongoDB Atlas Vector Index.")
            print("Fix: Go to Atlas -> Search -> Edit Vector Index -> Add: {\"path\": \"city\", \"type\": \"filter\"}")
            # Fallback: retry without filters if the index is missing
            del search_params["filter"]
            cursor = db[collection_name].aggregate(pipeline)
            return await cursor.to_list(length=limit)
        raise e
