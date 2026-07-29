from sentence_transformers import SentenceTransformer
from config.database import get_db
import asyncio

model = SentenceTransformer("BAAI/bge-small-en-v1.5")

def build_doc(item, collection_name):
    if collection_name == "cities":
        return f"City: {item.get('city')}. Country: {item.get('country')}. Description: {item.get('admin_name', '')}."
    elif collection_name == "hotels":
        return f"Hotel: {item.get('name')}. City: {item.get('city')}. Amenities: {', '.join(item.get('amenities', []))}. Rating: {item.get('rating')}."
    elif collection_name == "restaurants":
        return f"Restaurant: {item.get('restaurantName')}. City: {item.get('city')}. Cuisine: {', '.join(item.get('cuisines', []))}. Rating: {item.get('aggregateRating')}."
    return ""

async def embed_collection(collection_name):
    db = get_db()
    if db is None: return
    
    collection = db[collection_name]
    # Find items without embeddings
    cursor = collection.find({"embedding": {"$exists": False}})
    items = await cursor.to_list(length=1000)
    
    if not items:
        print(f"✅ {collection_name} already embedded.")
        return

    print(f"🚀 Embedding {len(items)} items in {collection_name}...")
    for item in items:
        text = build_doc(item, collection_name)
        if not text: continue
        
        vector = model.encode(text, normalize_embeddings=True).tolist()
        await collection.update_one({"_id": item["_id"]}, {"$set": {"embedding": vector}})

async def generate_all_embeddings():
    # Only 3 critical collections
    for col in ["cities", "hotels", "restaurants"]:
        await embed_collection(col)
    print("🎉 Core Database Embedding complete!")
