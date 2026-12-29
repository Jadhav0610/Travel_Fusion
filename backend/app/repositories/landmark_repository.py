import re
from typing import Optional

from beanie import PydanticObjectId

from app.models.landmark import Landmark


class LandmarkRepository:
    @staticmethod
    async def get_by_id(landmark_id: str) -> Optional[Landmark]:
        return await Landmark.get(PydanticObjectId(landmark_id))

    @staticmethod
    async def get_by_class_label(class_label: str) -> Optional[Landmark]:
        return await Landmark.find_one(Landmark.class_label == class_label)

    @staticmethod
    async def list_all(state: Optional[str] = None, page: int = 1, page_size: int = 20) -> tuple[list[Landmark], int]:
        query = Landmark.find_all() if state is None else Landmark.find(Landmark.state == state)
        total = await query.count()
        items = await query.sort("-popularity_score").skip((page - 1) * page_size).limit(page_size).to_list()
        return items, total

    @staticmethod
    async def search(term: str, limit: int = 20) -> list[Landmark]:
        # Regex match instead of Mongo's $text operator: works without a text index, behaves
        # identically against real MongoDB and mongomock (used in tests), and is plenty fast
        # for a landmark set this size.
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        return await Landmark.find({"$or": [{"name": pattern}, {"aliases": pattern}]}).limit(limit).to_list()

    @staticmethod
    async def upsert(landmark: Landmark) -> Landmark:
        existing = await LandmarkRepository.get_by_class_label(landmark.class_label)
        if existing:
            update_data = landmark.model_dump(exclude={"id", "created_at"})
            await existing.set(update_data)
            return existing
        return await landmark.insert()

    @staticmethod
    async def increment_popularity(landmark_id: str, amount: float = 1.0) -> None:
        landmark = await Landmark.get(PydanticObjectId(landmark_id))
        if landmark:
            landmark.popularity_score += amount
            await landmark.save()
