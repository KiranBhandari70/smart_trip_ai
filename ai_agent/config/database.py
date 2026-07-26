import os
import certifi
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

# We prefer MONGO_URI (consistent with Node.js MONGODB_URI)
MONGO_URI = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "test")

class MongoDB:
    client: AsyncIOMotorClient = None
    db = None

db_instance = MongoDB()

async def connect_to_mongo():
    if db_instance.client is None:
        try:
            # Added tlsCAFile=certifi.where() to fix SSL handshake errors
            db_instance.client = AsyncIOMotorClient(
                MONGO_URI, 
                tlsCAFile=certifi.where()
            )
            db_instance.db = db_instance.client[DB_NAME]
            
            # Verify connection
            await db_instance.client.admin.command('ping')
            print(f"✅ Python AI connected to MongoDB Atlas: {DB_NAME}")
        except Exception as e:
            print(f"❌ MongoDB connection error: {e}")
            raise e

async def close_mongo_connection():
    if db_instance.client:
        db_instance.client.close()
        print("🛑 Python AI disconnected from MongoDB")

def get_db():
    return db_instance.db
