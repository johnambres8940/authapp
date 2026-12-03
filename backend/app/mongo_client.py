"""MongoDB: the `profiles` collection (one document per user, linked by user_id)."""
from pymongo import MongoClient
from pymongo.collection import Collection

from .config import settings

_collection: Collection | None = None


def get_profiles() -> Collection:
    """FastAPI dependency (tests replace it with an in-memory fake)."""
    global _collection
    if _collection is None:
        client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
        _collection = client[settings.MONGO_DB]["profiles"]
        _collection.create_index("user_id", unique=True)
    return _collection
