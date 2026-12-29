from typing import Optional

from beanie import PydanticObjectId

from app.core.exceptions import NotFoundException
from app.models.place import PLACE_CATEGORIES, Place
from app.repositories.place_repository import PlaceRepository

MAX_MAP_MARKERS = 3000


def parse_categories(raw: Optional[str]) -> Optional[list[str]]:
    if not raw:
        return None
    cats = [c.strip() for c in raw.split(",") if c.strip() in PLACE_CATEGORIES]
    return cats or None


def _marker(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name"),
        "category": doc["category"],
        "subtype": doc.get("subtype"),
        "latitude": doc["latitude"],
        "longitude": doc["longitude"],
        "city": doc.get("city"),
    }


class PlaceService:
    @staticmethod
    async def list_states() -> list[dict]:
        return await PlaceRepository.list_states()

    @staticmethod
    async def list_cities(state: Optional[str], q: Optional[str], limit: int) -> list[dict]:
        return await PlaceRepository.list_cities(state, q, limit)

    @staticmethod
    async def search(state, city, categories, q, page, page_size) -> tuple[list[Place], int]:
        return await PlaceRepository.search(state, city, parse_categories(categories), q, page, page_size)

    @staticmethod
    async def get(place_id: str) -> Place:
        place = await Place.get(PydanticObjectId(place_id))
        if place is None:
            raise NotFoundException("Place not found")
        return place

    @staticmethod
    async def in_bounds(south: float, west: float, north: float, east: float, categories: Optional[str]) -> dict:
        cats = parse_categories(categories)
        docs = await PlaceRepository.in_bounds(south, west, north, east, cats, MAX_MAP_MARKERS + 1)
        truncated = len(docs) > MAX_MAP_MARKERS
        docs = docs[:MAX_MAP_MARKERS]
        total = await PlaceRepository.count_in_bounds(south, west, north, east, cats) if truncated else len(docs)
        return {"places": [_marker(d) for d in docs], "total_in_view": total, "truncated": truncated}
