from app.models.favorite import Favorite
from app.repositories.favorite_repository import FavoriteRepository


class FavoriteService:
    @staticmethod
    async def toggle(user_id: str, target_type: str, target_id: str) -> tuple[bool, Favorite | None]:
        """Returns (is_now_favorited, favorite_or_none)."""
        existing = await FavoriteRepository.find(user_id, target_type, target_id)
        if existing:
            await FavoriteRepository.delete(existing)
            return False, None
        favorite = await FavoriteRepository.create(Favorite(user_id=user_id, target_type=target_type, target_id=target_id))
        return True, favorite

    @staticmethod
    async def list_for_user(user_id: str, target_type: str | None) -> list[Favorite]:
        return await FavoriteRepository.list_for_user(user_id, target_type)
