from typing import List, Optional

import pymongo
from pydantic import Field

from app.models.base import TimestampedDocument
from app.models.landmark import GeoPoint


class TouristPlace(TimestampedDocument):
    """Tourist attractions, distinct from the trained landmark set. Two sources:
    - "dataset": the Kaggle tourism datasets (scripts/seed_tourist_places.py)
    - "openstreetmap": named sights across all of India (scripts/import_osm_attractions.py)"""

    name: str
    state: str
    city: str
    location: Optional[GeoPoint] = None
    category: str  # historical | nature | adventure | religious | museum | shopping | nightlife | sightseeing
    kind: Optional[str] = None  # finer OSM type, e.g. "waterfall", "fort", "viewpoint"
    # "hidden gem" is not a stored category — it's derived from low `popularity` at query time (see TourismService).
    # For OSM places, popularity is a documentation score (Wikipedia/Wikidata/translated names), so a
    # hidden gem is a genuine sight that few sources write about yet.
    description: Optional[str] = None
    popularity: float = 0.0
    best_time_to_visit: Optional[str] = None
    image_urls: List[str] = Field(default_factory=list)

    source: str = "dataset"
    osm_id: Optional[str] = None
    osm_url: Optional[str] = None
    wikipedia_url: Optional[str] = None
    website: Optional[str] = None

    class Settings:
        name = "tourist_places"
        indexes = [
            [("state", pymongo.ASCENDING)],
            [("state", pymongo.ASCENDING), ("city", pymongo.ASCENDING)],
            [("category", pymongo.ASCENDING)],
            [("popularity", pymongo.DESCENDING)],
            [("osm_id", pymongo.ASCENDING)],
        ]


class Recommendation(TimestampedDocument):
    """Cached personalized recommendation set for a user, refreshed periodically by the recommender service."""

    user_id: str
    recommendation_type: str  # hotel | attraction | landmark
    item_ids: List[str] = Field(default_factory=list)
    reason: Optional[str] = None
    generated_at_context: dict = Field(default_factory=dict)  # snapshot of inputs used (age, budget, history…)

    class Settings:
        name = "recommendations"
        indexes = [
            [("user_id", pymongo.ASCENDING)],
            [("recommendation_type", pymongo.ASCENDING)],
        ]
