from typing import List, Optional

import pymongo
from pydantic import Field

from app.models.base import TimestampedDocument
from app.models.landmark import GeoPoint


class RouteQuery(TimestampedDocument):
    """Cached navigation route so repeated identical route requests skip the OpenRouteService call."""

    user_id: Optional[str] = None
    origin: GeoPoint
    destination: GeoPoint
    profile: str = "driving-car"  # driving-car | foot-walking | cycling-regular

    distance_km: float
    duration_minutes: float
    polyline: str  # encoded geometry returned by ORS
    steps: List[dict] = Field(default_factory=list)  # turn-by-turn instructions

    class Settings:
        name = "routes"
        indexes = [
            [("user_id", pymongo.ASCENDING)],
        ]
