from datetime import datetime

import pymongo

from app.models.base import TimestampedDocument
from app.models.landmark import GeoPoint


class WeatherCache(TimestampedDocument):
    """Short-lived cache (see Settings.expire_after_seconds) to avoid re-hitting OpenWeatherMap per request."""

    location_key: str  # e.g. "delhi" or "28.61,77.20" — lookup key
    location: GeoPoint
    current: dict  # temp, humidity, wind, condition, aqi...
    hourly_forecast: list[dict] = []
    weekly_forecast: list[dict] = []
    fetched_at: datetime

    class Settings:
        name = "weather_cache"
        indexes = [
            [("location_key", pymongo.ASCENDING)],
            [("fetched_at", pymongo.ASCENDING)],
        ]
