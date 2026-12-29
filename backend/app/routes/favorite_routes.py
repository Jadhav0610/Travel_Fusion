from fastapi import APIRouter, Depends

from app.authentication.dependencies import get_current_user
from app.controllers.favorite_controller import FavoriteController
from app.models.user import User

router = APIRouter(prefix="/favorites", tags=["Favorites"])


@router.post("/{target_type}/{target_id}/toggle", summary="Add or remove a landmark/hotel/place from favorites")
async def toggle(target_type: str, target_id: str, current_user: User = Depends(get_current_user)):
    return await FavoriteController.toggle(current_user, target_type, target_id)


@router.get("", summary="List the current user's favorites")
async def list_favorites(target_type: str | None = None, current_user: User = Depends(get_current_user)):
    return await FavoriteController.list_for_user(current_user, target_type)
