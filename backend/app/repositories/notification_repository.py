from typing import Optional

from beanie import PydanticObjectId

from app.models.notification import Notification


class NotificationRepository:
    @staticmethod
    async def get_by_id(notification_id: str) -> Optional[Notification]:
        return await Notification.get(PydanticObjectId(notification_id))

    @staticmethod
    async def create(notification: Notification) -> Notification:
        return await notification.insert()

    @staticmethod
    async def list_for_user(user_id: str, unread_only: bool = False) -> list[Notification]:
        query = Notification.find(Notification.user_id == user_id)
        if unread_only:
            query = query.find(Notification.is_read == False)  # noqa: E712
        return await query.sort("-created_at").to_list()

    @staticmethod
    async def count_unread(user_id: str) -> int:
        return await Notification.find(Notification.user_id == user_id, Notification.is_read == False).count()  # noqa: E712

    @staticmethod
    async def mark_all_read(user_id: str) -> None:
        await Notification.find(Notification.user_id == user_id, Notification.is_read == False).update(  # noqa: E712
            {"$set": {"is_read": True}}
        )
