import re
from typing import Optional

from app.models.place import Place


def _base_filter(state: Optional[str], city: Optional[str], categories: Optional[list[str]], q: Optional[str]) -> dict:
    filt: dict = {}
    if state:
        filt["state"] = state
    if city:
        filt["city"] = city
    if categories:
        filt["category"] = {"$in": categories}
    if q:
        filt["name"] = {"$regex": re.escape(q.strip()), "$options": "i"}
    return filt


class PlaceRepository:
    @staticmethod
    def collection():
        return Place.get_motor_collection()

    @staticmethod
    async def list_states() -> list[dict]:
        pipeline = [
            {"$group": {"_id": {"state": "$state", "category": "$category"}, "count": {"$sum": 1}}},
            {"$group": {"_id": "$_id.state", "total": {"$sum": "$count"}, "by_category": {"$push": {"k": "$_id.category", "v": "$count"}}}},
            {"$project": {"_id": 0, "state": "$_id", "total": 1, "by_category": {"$arrayToObject": "$by_category"}}},
            {"$sort": {"state": 1}},
        ]
        return await PlaceRepository.collection().aggregate(pipeline).to_list(None)

    @staticmethod
    async def list_cities(state: Optional[str], q: Optional[str], limit: int) -> list[dict]:
        match: dict = {}
        if state:
            match["state"] = state
        if q:
            match["city"] = {"$regex": "^" + re.escape(q.strip()), "$options": "i"}
        pipeline = [
            {"$match": match},
            {
                "$group": {
                    "_id": {"state": "$state", "city": "$city", "category": "$category"},
                    "count": {"$sum": 1},
                    "lat": {"$avg": "$latitude"},
                    "lon": {"$avg": "$longitude"},
                }
            },
            {
                "$group": {
                    "_id": {"state": "$_id.state", "city": "$_id.city"},
                    "total": {"$sum": "$count"},
                    "by_category": {"$push": {"k": "$_id.category", "v": "$count"}},
                    "latitude": {"$avg": "$lat"},
                    "longitude": {"$avg": "$lon"},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "state": "$_id.state",
                    "city": "$_id.city",
                    "total": 1,
                    "latitude": 1,
                    "longitude": 1,
                    "by_category": {"$arrayToObject": "$by_category"},
                }
            },
            {"$sort": {"total": -1}},
            {"$limit": limit},
        ]
        return await PlaceRepository.collection().aggregate(pipeline, allowDiskUse=True).to_list(None)

    @staticmethod
    async def search(
        state: Optional[str], city: Optional[str], categories: Optional[list[str]], q: Optional[str], page: int, page_size: int
    ) -> tuple[list[Place], int]:
        filt = _base_filter(state, city, categories, q)
        col = PlaceRepository.collection()
        total = await col.count_documents(filt)

        # Named places A→Z (case-insensitive) first, unnamed ones (common for petrol pumps) after —
        # Mongo sorts nulls first, so page across the two groups explicitly.
        named_filt = {**filt, "name": filt.get("name", {"$ne": None})}
        named_total = await col.count_documents(named_filt) if "name" not in filt else total
        skip = (page - 1) * page_size
        collation = {"locale": "en", "strength": 2}

        docs: list[dict] = []
        if skip < named_total:
            docs = await col.find(named_filt).collation(collation).sort("name", 1).skip(skip).limit(page_size).to_list(None)
        remaining = page_size - len(docs)
        if remaining > 0 and "name" not in filt:
            unnamed_skip = max(0, skip - named_total)
            docs += await col.find({**filt, "name": None}).sort("_id", 1).skip(unnamed_skip).limit(remaining).to_list(None)

        return [Place.model_validate({**d, "id": d["_id"]}) for d in docs], total

    @staticmethod
    async def in_bounds(south: float, west: float, north: float, east: float, categories: Optional[list[str]], limit: int) -> list[dict]:
        filt: dict = {
            "location": {
                "$geoWithin": {
                    "$geometry": {
                        "type": "Polygon",
                        "coordinates": [[[west, south], [east, south], [east, north], [west, north], [west, south]]],
                    }
                }
            }
        }
        if categories:
            filt["category"] = {"$in": categories}
        projection = {"_id": 1, "name": 1, "category": 1, "subtype": 1, "latitude": 1, "longitude": 1, "city": 1}
        cursor = PlaceRepository.collection().find(filt, projection).limit(limit)
        return await cursor.to_list(None)

    @staticmethod
    async def count_in_bounds(south: float, west: float, north: float, east: float, categories: Optional[list[str]]) -> int:
        filt: dict = {"latitude": {"$gte": south, "$lte": north}, "longitude": {"$gte": west, "$lte": east}}
        if categories:
            filt["category"] = {"$in": categories}
        return await PlaceRepository.collection().count_documents(filt)

    @staticmethod
    async def nearby(latitude: float, longitude: float, category: str, radius_meters: int, limit: int) -> list[dict]:
        filt = {
            "category": category,
            "name": {"$ne": None},
            "location": {
                "$nearSphere": {
                    "$geometry": {"type": "Point", "coordinates": [longitude, latitude]},
                    "$maxDistance": radius_meters,
                }
            },
        }
        return await PlaceRepository.collection().find(filt).limit(limit).to_list(None)
