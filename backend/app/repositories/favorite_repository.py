from typing import Optional

from app.models.favorite import Favorite


class FavoriteRepository:
    @staticmethod
    async def find(user_id: str, target_type: str, target_id: str) -> Optional[Favorite]:
        return await Favorite.find_one(
            Favorite.user_id == user_id, Favorite.target_type == target_type, Favorite.target_id == target_id
        )

    @staticmethod
    async def create(favorite: Favorite) -> Favorite:
        return await favorite.insert()

    @staticmethod
    async def delete(favorite: Favorite) -> None:
        await favorite.delete()

    @staticmethod
    async def list_for_user(user_id: str, target_type: Optional[str] = None) -> list[Favorite]:
        query = Favorite.find(Favorite.user_id == user_id)
        if target_type:
            query = query.find(Favorite.target_type == target_type)
        return await query.sort("-created_at").to_list()
