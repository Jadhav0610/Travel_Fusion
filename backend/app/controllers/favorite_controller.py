from app.models.user import User
from app.services.favorite_service import FavoriteService
from app.utils.response import success_response


class FavoriteController:
    @staticmethod
    async def toggle(current_user: User, target_type: str, target_id: str) -> dict:
        is_favorited, favorite = await FavoriteService.toggle(str(current_user.id), target_type, target_id)
        return success_response(
            {"is_favorited": is_favorited, "favorite": favorite.model_dump(mode="json") if favorite else None},
            message="Added to favorites" if is_favorited else "Removed from favorites",
        )

    @staticmethod
    async def list_for_user(current_user: User, target_type: str | None) -> dict:
        favorites = await FavoriteService.list_for_user(str(current_user.id), target_type)
        return success_response([f.model_dump(mode="json") for f in favorites])
