import re
from typing import Optional

from beanie import PydanticObjectId

from app.models.recommendation import TouristPlace

SORTS = {
    "popular": [("popularity", -1), ("name", 1)],
    "name": [("name", 1)],
}


def _filter(
    state: Optional[str] = None,
    city: Optional[str] = None,
    category: Optional[str] = None,
    categories: Optional[list[str]] = None,
    q: Optional[str] = None,
    max_popularity: Optional[float] = None,
) -> dict:
    filt: dict = {}
    if state:
        filt["state"] = state
    if city:
        filt["city"] = city
    if category:
        filt["category"] = category
    elif categories:
        filt["category"] = {"$in": categories}
    if q:
        filt["name"] = {"$regex": re.escape(q.strip()), "$options": "i"}
    if max_popularity is not None:
        filt["popularity"] = {"$lte": max_popularity}
    return filt


class TouristPlaceRepository:
    @staticmethod
    async def get_by_id(place_id: str) -> Optional[TouristPlace]:
        return await TouristPlace.get(PydanticObjectId(place_id))

    @staticmethod
    async def find_by_name_and_city(name: str, city: str) -> Optional[TouristPlace]:
        return await TouristPlace.find_one(TouristPlace.name == name, TouristPlace.city == city)

    @staticmethod
    async def upsert(place: TouristPlace) -> TouristPlace:
        existing = await TouristPlaceRepository.find_by_name_and_city(place.name, place.city)
        if existing:
            update_data = place.model_dump(exclude={"id", "created_at"})
            await existing.set(update_data)
            return existing
        return await place.insert()

    @staticmethod
    async def list_by_filters(
        state: Optional[str] = None,
        category: Optional[str] = None,
        categories: Optional[list[str]] = None,
        page: int = 1,
        page_size: int = 20,
        city: Optional[str] = None,
        q: Optional[str] = None,
        max_popularity: Optional[float] = None,
        sort: str = "popular",
    ) -> tuple[list[TouristPlace], int]:
        filt = _filter(state, city, category, categories, q, max_popularity)
        col = TouristPlace.get_motor_collection()
        total = await col.count_documents(filt)
        cursor = col.find(filt).collation({"locale": "en", "strength": 2}).sort(SORTS.get(sort, SORTS["popular"]))
        docs = await cursor.skip((page - 1) * page_size).limit(page_size).to_list(None)
        return [TouristPlace.model_validate({**d, "id": d["_id"]}) for d in docs], total

    @staticmethod
    async def get_by_state(state: str, limit: int = 20) -> list[TouristPlace]:
        return await TouristPlace.find(TouristPlace.state == state).sort("-popularity").limit(limit).to_list()

    @staticmethod
    async def get_hidden_gems(
        state: Optional[str],
        popularity_ceiling: float,
        limit: int = 10,
        city: Optional[str] = None,
        category: Optional[str] = None,
        q: Optional[str] = None,
        page: int = 1,
    ) -> tuple[list[TouristPlace], int]:
        """'Hidden gems' aren't a stored category — they're places at or below a popularity threshold,
        i.e. worth visiting but not widely covered yet. Best-documented gems come first. See
        TourismService for the threshold."""
        return await TouristPlaceRepository.list_by_filters(
            state=state, city=city, category=category, q=q, max_popularity=popularity_ceiling, page=page, page_size=limit
        )

    @staticmethod
    async def list_states(popularity_ceiling: float) -> list[dict]:
        pipeline = [
            {
                "$group": {
                    "_id": "$state",
                    "places": {"$sum": 1},
                    "hidden_gems": {"$sum": {"$cond": [{"$lte": ["$popularity", popularity_ceiling]}, 1, 0]}},
                }
            },
            {"$project": {"_id": 0, "state": "$_id", "places": 1, "hidden_gems": 1}},
            {"$sort": {"state": 1}},
        ]
        return await TouristPlace.get_motor_collection().aggregate(pipeline).to_list(None)

    @staticmethod
    async def list_cities(state: Optional[str], popularity_ceiling: float, limit: int) -> list[dict]:
        match = {"state": state} if state else {}
        pipeline = [
            {"$match": match},
            {
                "$group": {
                    "_id": {"state": "$state", "city": "$city"},
                    "places": {"$sum": 1},
                    "hidden_gems": {"$sum": {"$cond": [{"$lte": ["$popularity", popularity_ceiling]}, 1, 0]}},
                }
            },
            {"$project": {"_id": 0, "state": "$_id.state", "city": "$_id.city", "places": 1, "hidden_gems": 1}},
            {"$sort": {"places": -1}},
            {"$limit": limit},
        ]
        return await TouristPlace.get_motor_collection().aggregate(pipeline).to_list(None)

    @staticmethod
    async def category_counts(state: Optional[str], city: Optional[str], max_popularity: Optional[float]) -> dict[str, int]:
        pipeline = [
            {"$match": _filter(state=state, city=city, max_popularity=max_popularity)},
            {"$group": {"_id": "$category", "n": {"$sum": 1}}},
        ]
        rows = await TouristPlace.get_motor_collection().aggregate(pipeline).to_list(None)
        return {r["_id"]: r["n"] for r in rows}
