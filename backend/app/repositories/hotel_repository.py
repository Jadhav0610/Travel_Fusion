import re
from typing import Optional

from beanie import PydanticObjectId
from beanie.operators import LTE

from app.models.hotel import Hotel

# "Best rated" = guest rating first, then how many reviews back it, then official star class.
BEST_RATED = [("rating", -1), ("review_count", -1), ("stars", -1), ("name", 1)]
SORTS = {
    "best_rated": BEST_RATED,
    "stars": [("stars", -1), ("rating", -1), ("name", 1)],
    "name": [("name", 1)],
    "price_low": [("price_per_night_inr", 1), *BEST_RATED],
    "price_high": [("price_per_night_inr", -1), *BEST_RATED],
}


class HotelRepository:
    @staticmethod
    async def get_by_id(hotel_id: str) -> Optional[Hotel]:
        return await Hotel.get(PydanticObjectId(hotel_id))

    @staticmethod
    async def create(hotel: Hotel) -> Hotel:
        return await hotel.insert()

    @staticmethod
    async def update(hotel: Hotel, updates: dict) -> Hotel:
        await hotel.set(updates)
        return hotel

    @staticmethod
    async def delete(hotel: Hotel) -> None:
        await hotel.delete()

    @staticmethod
    async def recommend(
        city: Optional[str] = None,
        max_budget_inr: Optional[float] = None,
        min_rating: Optional[float] = None,
        travel_type: Optional[str] = None,
        limit: int = 20,
    ) -> list[Hotel]:
        query = Hotel.find(Hotel.is_available == True)  # noqa: E712
        if city:
            query = query.find(Hotel.city == city)
        if max_budget_inr:
            query = query.find(LTE(Hotel.price_per_night_inr, max_budget_inr))
        if min_rating:
            query = query.find(Hotel.rating >= min_rating)
        if travel_type:
            query = query.find(Hotel.hotel_type == travel_type)

        return await query.sort([(f, d) for f, d in BEST_RATED]).limit(limit).to_list()

    @staticmethod
    async def list_states() -> list[dict]:
        pipeline = [
            {"$match": {"is_available": True}},
            {"$group": {"_id": "$state", "hotels": {"$sum": 1}}},
            {"$project": {"_id": 0, "state": "$_id", "hotels": 1}},
            {"$sort": {"state": 1}},
        ]
        return await Hotel.get_motor_collection().aggregate(pipeline).to_list(None)

    @staticmethod
    async def list_cities(state: Optional[str], limit: int) -> list[dict]:
        match: dict = {"is_available": True}
        if state:
            match["state"] = state
        pipeline = [
            {"$match": match},
            {
                "$group": {
                    "_id": {"state": "$state", "city": "$city"},
                    "hotels": {"$sum": 1},
                    "rated": {"$sum": {"$cond": [{"$or": [{"$gt": ["$rating", 0]}, {"$gt": ["$stars", 0]}]}, 1, 0]}},
                }
            },
            {"$project": {"_id": 0, "state": "$_id.state", "city": "$_id.city", "hotels": 1, "rated": 1}},
            {"$sort": {"hotels": -1}},
            {"$limit": limit},
        ]
        return await Hotel.get_motor_collection().aggregate(pipeline).to_list(None)

    @staticmethod
    async def browse(
        state: Optional[str],
        city: Optional[str],
        q: Optional[str],
        min_rating: Optional[float],
        min_stars: Optional[float],
        max_budget_inr: Optional[float],
        travel_type: Optional[str],
        sort: str,
        page: int,
        page_size: int,
    ) -> tuple[list[Hotel], int]:
        filt: dict = {"is_available": True}
        if state:
            filt["state"] = state
        if city:
            filt["city"] = city
        if q:
            filt["name"] = {"$regex": re.escape(q.strip()), "$options": "i"}
        if min_rating:
            filt["rating"] = {"$gte": min_rating}
        if min_stars:
            filt["stars"] = {"$gte": min_stars}
        if max_budget_inr:
            filt["price_per_night_inr"] = {"$lte": max_budget_inr}
        if travel_type:
            filt["hotel_type"] = travel_type

        col = Hotel.get_motor_collection()
        total = await col.count_documents(filt)
        cursor = col.find(filt).collation({"locale": "en", "strength": 2}).sort(SORTS.get(sort, SORTS["best_rated"]))
        docs = await cursor.skip((page - 1) * page_size).limit(page_size).to_list(None)
        return [Hotel.model_validate({**d, "id": d["_id"]}) for d in docs], total

    @staticmethod
    async def set_guest_rating(hotel_id: str, rating: float, review_count: int) -> None:
        await Hotel.get_motor_collection().update_one(
            {"_id": PydanticObjectId(hotel_id)}, {"$set": {"rating": rating, "review_count": review_count}}
        )

    @staticmethod
    async def find_by_name_and_city(name: str, city: str) -> Optional[Hotel]:
        return await Hotel.find_one(Hotel.name == name, Hotel.city == city)

    @staticmethod
    async def list_by_city(city: str, page: int = 1, page_size: int = 20) -> tuple[list[Hotel], int]:
        query = Hotel.find(Hotel.city == city)
        total = await query.count()
        items = await query.sort([(f, d) for f, d in BEST_RATED]).skip((page - 1) * page_size).limit(page_size).to_list()
        return items, total
