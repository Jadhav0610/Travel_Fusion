from typing import Optional

import pymongo
from pydantic import BaseModel, Field

from app.models.base import TimestampedDocument

# The five map categories, each backed by real OpenStreetMap data imported for all of India by
# scripts/import_osm_places.py. `subtype` keeps the raw OSM value (e.g. "guest_house", "museum").
PLACE_CATEGORIES = ("hotel", "restaurant", "hospital", "petrol_pump", "attraction")


class GeoJSONPoint(BaseModel):
    type: str = "Point"
    coordinates: list[float]  # [longitude, latitude] — GeoJSON order, required by the 2dsphere index


class Place(TimestampedDocument):
    osm_id: str  # "node/123" | "way/456" | "relation/789" — stable upsert key across re-imports
    name: Optional[str] = None
    category: str
    subtype: Optional[str] = None

    # `city` is the nearest OSM city/town to the place (OSM's own addr:city tag is missing on most
    # POIs in India, so it can't be relied on); `state` is the state whose boundary contains it
    city: str
    state: str
    distance_to_city_km: Optional[float] = None

    location: GeoJSONPoint
    latitude: float
    longitude: float

    address: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    opening_hours: Optional[str] = None
    cuisine: Optional[str] = None
    stars: Optional[float] = None
    brand: Optional[str] = None
    osm_url: str

    class Settings:
        name = "places"
        use_state_management = True
        indexes = [
            pymongo.IndexModel([("osm_id", pymongo.ASCENDING)], unique=True),
            [("state", pymongo.ASCENDING), ("city", pymongo.ASCENDING), ("category", pymongo.ASCENDING)],
            [("category", pymongo.ASCENDING), ("state", pymongo.ASCENDING)],
            pymongo.IndexModel([("location", pymongo.GEOSPHERE)]),
            pymongo.IndexModel([("name", pymongo.TEXT)]),
        ]


class PlaceStats(BaseModel):
    total: int = 0
    by_category: dict[str, int] = Field(default_factory=dict)
