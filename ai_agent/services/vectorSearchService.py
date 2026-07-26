from sentence_transformers import SentenceTransformer
from config.database import get_db

# Reuse the same model for consistency
model = SentenceTransformer("BAAI/bge-small-en-v1.5")

async def semantic_search(query, country=None, attr_type=None, limit=5):
    """
    Phase 10: Hybrid Retrieval.
    Combines semantic vector search with structured filters.
    """
    db = get_db()
    if db is None: return []

    query_vector = model.encode(query, normalize_embeddings=True).tolist()

    # Define the search parameters
    search_query = {
        "index": "vector_index",
        "path": "embedding",
        "queryVector": query_vector,
        "numCandidates": 100,
        "limit": limit
    }

    # Add categorical filters if they exist (This is the 'Hybrid' part)
    # Note: Using 'filter' within $vectorSearch requires a specific Atlas index configuration
    if country or attr_type:
        filter_list = []
        if country:
            filter_list.append({"country": {"$eq": country}})
        if attr_type:
            filter_list.append({"type": {"$eq": attr_type}})
        
        search_query["filter"] = {"$and": filter_list}

    pipeline = [
        {"$vectorSearch": search_query},
        {
            "$project": {
                "_id": 0,
                "destinationName": 1,
                "country": 1,
                "type": 1,
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ]

    cursor = db["attractions"].aggregate(pipeline)
    return await cursor.to_list(length=limit)
