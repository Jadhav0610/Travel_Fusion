from app.models.user import User
from app.services.notification_service import NotificationService
from app.utils.response import success_response


class NotificationController:
    @staticmethod
    async def list_for_user(current_user: User, unread_only: bool) -> dict:
        notifications = await NotificationService.list_for_user(str(current_user.id), unread_only)
        unread_count = await NotificationService.unread_count(str(current_user.id))
        return success_response({
            "notifications": [n.model_dump(mode="json") for n in notifications],
            "unread_count": unread_count,
        })

    @staticmethod
    async def mark_read(notification_id: str, current_user: User) -> dict:
        notification = await NotificationService.mark_read(notification_id, str(current_user.id))
        return success_response(notification.model_dump(mode="json"))

    @staticmethod
    async def mark_all_read(current_user: User) -> dict:
        await NotificationService.mark_all_read(str(current_user.id))
        return success_response(message="All notifications marked as read")
