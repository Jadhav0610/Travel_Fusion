from typing import Optional

from beanie import PydanticObjectId

from app.models.trip import Trip


class TripRepository:
    @staticmethod
    async def get_by_id(trip_id: str) -> Optional[Trip]:
        return await Trip.get(PydanticObjectId(trip_id))

    @staticmethod
    async def create(trip: Trip) -> Trip:
        return await trip.insert()

    @staticmethod
    async def list_for_user(user_id: str, status: Optional[str] = None) -> list[Trip]:
        query = Trip.find(Trip.user_id == user_id)
        if status:
            query = query.find(Trip.status == status)
        return await query.sort("-created_at").to_list()

    @staticmethod
    async def update(trip: Trip, updates: dict) -> Trip:
        await trip.set(updates)
        return trip

    @staticmethod
    async def delete(trip: Trip) -> None:
        await trip.delete()
