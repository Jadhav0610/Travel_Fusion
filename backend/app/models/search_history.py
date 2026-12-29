import pymongo

from app.models.base import TimestampedDocument


class SearchHistory(TimestampedDocument):
    user_id: str
    query: str
    search_type: str = "general"  # general | landmark | hotel | destination

    class Settings:
        name = "search_history"
        indexes = [
            [("user_id", pymongo.ASCENDING)],
            [("created_at", pymongo.DESCENDING)],
        ]
