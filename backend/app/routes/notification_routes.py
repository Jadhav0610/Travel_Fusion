from fastapi import APIRouter, Depends

from app.authentication.dependencies import get_current_user
from app.controllers.notification_controller import NotificationController
from app.models.user import User

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", summary="List the current user's notifications")
async def list_notifications(unread_only: bool = False, current_user: User = Depends(get_current_user)):
    return await NotificationController.list_for_user(current_user, unread_only)


@router.post("/{notification_id}/read", summary="Mark a single notification as read")
async def mark_read(notification_id: str, current_user: User = Depends(get_current_user)):
    return await NotificationController.mark_read(notification_id, current_user)


@router.post("/read-all", summary="Mark all notifications as read")
async def mark_all_read(current_user: User = Depends(get_current_user)):
    return await NotificationController.mark_all_read(current_user)
