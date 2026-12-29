from datetime import datetime, timezone
from typing import Optional

from beanie import PydanticObjectId

from app.models.user import User


class UserRepository:
    @staticmethod
    async def get_by_id(user_id: str) -> Optional[User]:
        return await User.get(PydanticObjectId(user_id))

    @staticmethod
    async def get_by_email(email: str) -> Optional[User]:
        return await User.find_one(User.email == email)

    @staticmethod
    async def create(user: User) -> User:
        return await user.insert()

    @staticmethod
    async def update(user: User, updates: dict) -> User:
        updates["updated_at"] = datetime.now(timezone.utc)
        await user.set(updates)
        return user

    @staticmethod
    async def mark_email_verified(user: User) -> User:
        user.is_email_verified = True
        await user.save()
        return user

    @staticmethod
    async def update_last_login(user: User) -> None:
        await user.set({"last_login_at": datetime.now(timezone.utc).isoformat()})
