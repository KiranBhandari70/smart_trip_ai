from config.database import get_db

async def get_attractions_count():
    db = get_db()
    if db is None:
        return 0
    return await db["attractions"].count_documents({})

async def get_sample_attractions(limit=5):
    db = get_db()
    if db is None:
        return []
    cursor = db["attractions"].find({}, {"_id": 0}).limit(limit)
    return await cursor.to_list(length=limit)
