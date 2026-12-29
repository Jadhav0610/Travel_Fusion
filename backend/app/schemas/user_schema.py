from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    phone_number: str | None = None
    profile_picture_url: str | None = None
    role: str
    is_email_verified: bool
    travel_preferences: dict = {}
    created_at: datetime

    @staticmethod
    def from_document(user) -> "UserResponse":
        return UserResponse(
            id=str(user.id),
            name=user.name,
            email=user.email,
            phone_number=user.phone_number,
            profile_picture_url=user.profile_picture_url,
            role=user.role.value if hasattr(user.role, "value") else user.role,
            is_email_verified=user.is_email_verified,
            travel_preferences=user.travel_preferences,
            created_at=user.created_at,
        )


class UserUpdateRequest(BaseModel):
    name: str | None = None
    phone_number: str | None = None
    profile_picture_url: str | None = None
    travel_preferences: dict | None = None
