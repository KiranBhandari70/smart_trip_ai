from sentence_transformers import SentenceTransformer
from config.database import get_db
import asyncio

# Phase 5: Load the specific BGE model requested
# bge-small-en-v1.5 is fast and efficient for production
model = SentenceTransformer("BAAI/bge-small-en-v1.5")

def build_attraction_document(attraction):
    """
    Phase 4: Document building pipeline.
    We combine structured data into a semantic string for the embedding model.
    """
    name = attraction.get('destinationName', 'Unknown')
    country = attraction.get('country', '')
    attr_type = attraction.get('type', 'Attraction')
    season = attraction.get('bestSeason', 'Anytime')
    
    # We create a rich description that the semantic search can "understand"
    doc = f"Destination: {name}. Location: {country}. Type: {attr_type}. Best Season: {season}."
    
    return doc.strip()

async def generate_all_embeddings():
    """
    Phase 6 & 7: Generate and store embeddings.
    Processes documents and saves them to MongoDB Atlas.
    """
    db = get_db()
    if db is None:
        print("❌ Database not connected")
        return

    collection = db["attractions"]
    
    # Fetch all attractions that don't have embeddings yet
    # In production, we'd do this in batches
    cursor = collection.find({"embedding": {"$exists": False}})
    attractions = await cursor.to_list(length=1000)

    if not attractions:
        print("✅ All attractions already have embeddings.")
        return

    print(f"🚀 Processing {len(attractions)} attractions...")

    for attr in attractions:
        text_doc = build_attraction_document(attr)
        
        # Generate the vector
        embedding = model.encode(text_doc, normalize_embeddings=True).tolist()

        # Phase 7: Store back to MongoDB
        await collection.update_one(
            {"_id": attr["_id"]},
            {
                "$set": {
                    "embedding": embedding,
                    "metadata": {
                        "text_blob": text_doc,
                        "processed_at": asyncio.get_event_loop().time()
                    }
                }
            }
        )
    
    print("🎉 Embedding phase complete!")

if __name__ == "__main__":
    # For standalone testing
    from config.database import connect_to_mongo
    async def run():
        await connect_to_mongo()
        await generate_all_embeddings()
    asyncio.run(run())
