from typing import List, Optional

import pymongo
from pydantic import Field

from app.models.base import TimestampedDocument


class Review(TimestampedDocument):
    user_id: str
    target_type: str  # landmark | hotel | tourist_place
    target_id: str

    rating: float  # 1.0 - 5.0
    title: Optional[str] = None
    comment: str
    image_urls: List[str] = Field(default_factory=list)

    liked_by_user_ids: List[str] = Field(default_factory=list)
    reported_by_user_ids: List[str] = Field(default_factory=list)
    is_hidden: bool = False

    class Settings:
        name = "reviews"
        indexes = [
            [("target_type", pymongo.ASCENDING), ("target_id", pymongo.ASCENDING)],
            [("user_id", pymongo.ASCENDING)],
            [("rating", pymongo.DESCENDING)],
        ]
