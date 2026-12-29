import pymongo

from app.models.base import TimestampedDocument


class Favorite(TimestampedDocument):
    user_id: str
    target_type: str  # landmark | hotel | tourist_place
    target_id: str

    class Settings:
        name = "favorites"
        indexes = [
            [("user_id", pymongo.ASCENDING), ("target_type", pymongo.ASCENDING), ("target_id", pymongo.ASCENDING)],
        ]
