from fastapi import APIRouter, Depends

from app.authentication.dependencies import get_current_user
from app.controllers.user_controller import UserController
from app.models.user import User
from app.schemas.user_schema import UserUpdateRequest

router = APIRouter(prefix="/users", tags=["Users"])


@router.patch("/me", summary="Update the current user's profile")
async def update_profile(payload: UserUpdateRequest, current_user: User = Depends(get_current_user)):
    return await UserController.update_profile(current_user, payload)


@router.get("/me/history", summary="Get the current user's trips, predictions, and favorites")
async def get_history(current_user: User = Depends(get_current_user)):
    return await UserController.get_history(current_user)


@router.delete("/me", summary="Deactivate the current user's account")
async def deactivate(current_user: User = Depends(get_current_user)):
    return await UserController.deactivate(current_user)
