from enum import Enum

import pymongo

from app.models.base import TimestampedDocument


class NotificationType(str, Enum):
    TRIP_REMINDER = "trip_reminder"
    WEATHER_ALERT = "weather_alert"
    HOTEL_PRICE_CHANGE = "hotel_price_change"
    UPCOMING_TRIP = "upcoming_trip"
    BUDGET_ALERT = "budget_alert"
    FAVORITE_UPDATE = "favorite_update"


class Notification(TimestampedDocument):
    user_id: str
    type: NotificationType
    title: str
    message: str
    is_read: bool = False
    related_entity_id: str | None = None

    class Settings:
        name = "notifications"
        indexes = [
            [("user_id", pymongo.ASCENDING), ("is_read", pymongo.ASCENDING)],
            [("created_at", pymongo.DESCENDING)],
        ]
