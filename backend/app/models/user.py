from datetime import datetime
from enum import Enum
from typing import List, Optional

import pymongo
from beanie import Indexed
from pydantic import EmailStr, Field

from app.models.base import TimestampedDocument


class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"


class User(TimestampedDocument):
    name: str
    email: Indexed(EmailStr, unique=True)
    phone_number: Optional[str] = None
    hashed_password: str
    profile_picture_url: Optional[str] = None
    role: UserRole = UserRole.USER

    is_active: bool = True
    is_email_verified: bool = False

    # travel preferences drive recommendation personalization (Phase 9)
    travel_preferences: dict = Field(default_factory=dict)  # e.g. {"budget_range": "medium", "style": ["adventure"]}
    favorite_place_ids: List[str] = Field(default_factory=list)

    last_login_at: Optional[str] = None

    # OTP verification (hashed, never store the raw code)
    otp_code_hash: Optional[str] = None
    otp_expires_at: Optional[datetime] = None

    class Settings:
        name = "users"
        indexes = [
            [("email", pymongo.ASCENDING)],
            [("created_at", pymongo.DESCENDING)],
        ]
