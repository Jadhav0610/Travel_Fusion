from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.notification import Notification, NotificationType
from app.repositories.notification_repository import NotificationRepository


class NotificationService:
    @staticmethod
    async def create(user_id: str, type_: NotificationType, title: str, message: str, related_entity_id: str | None = None) -> Notification:
        """Called by other services (budget, trips, hotels...) to push a notification — not just
        exposed as a raw CRUD endpoint. See BudgetService for a live example (budget_alert)."""
        notification = Notification(user_id=user_id, type=type_, title=title, message=message, related_entity_id=related_entity_id)
        return await NotificationRepository.create(notification)

    @staticmethod
    async def list_for_user(user_id: str, unread_only: bool) -> list[Notification]:
        return await NotificationRepository.list_for_user(user_id, unread_only)

    @staticmethod
    async def unread_count(user_id: str) -> int:
        return await NotificationRepository.count_unread(user_id)

    @staticmethod
    async def mark_read(notification_id: str, user_id: str) -> Notification:
        notification = await NotificationRepository.get_by_id(notification_id)
        if notification is None:
            raise NotFoundException("Notification not found")
        if notification.user_id != user_id:
            raise ForbiddenException("This notification does not belong to you")
        notification.is_read = True
        await notification.save()
        return notification

    @staticmethod
    async def mark_all_read(user_id: str) -> None:
        await NotificationRepository.mark_all_read(user_id)
