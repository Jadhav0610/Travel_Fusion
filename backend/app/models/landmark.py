from typing import List, Optional

import pymongo
from beanie import Indexed
from pydantic import BaseModel, Field

from app.models.base import TimestampedDocument


class GeoPoint(BaseModel):
    latitude: float
    longitude: float


class NearbyPlace(BaseModel):
    name: str
    type: str  # hotel | restaurant | cafe | attraction
    distance_km: Optional[float] = None
    rating: Optional[float] = None


class FAQItem(BaseModel):
    question: str
    answer: str


class Landmark(TimestampedDocument):
    # identity — must match the CNN class label used by ai/vision (see ai/vision/class_map.json)
    class_label: Indexed(str, unique=True)
    name: str
    aliases: List[str] = Field(default_factory=list)

    # location
    state: str
    city: str
    location: GeoPoint
    nearest_railway_station: Optional[str] = None
    nearest_airport: Optional[str] = None
    nearest_bus_stop: Optional[str] = None

    # historical info
    description: str
    history: str
    construction_year: Optional[str] = None
    architect: Optional[str] = None
    dynasty: Optional[str] = None
    architectural_style: Optional[str] = None
    unesco_status: bool = False
    builder: Optional[str] = None

    # visitor info
    opening_time: Optional[str] = None
    closing_time: Optional[str] = None
    entry_fee_inr: Optional[dict] = None  # {"indian": 50, "foreigner": 600}
    photography_rules: Optional[str] = None
    best_season: Optional[str] = None
    average_visit_duration_hours: Optional[float] = None

    # nearby (denormalized for fast landmark-page render; sourced from tourism/hotel datasets)
    nearby_hotels: List[NearbyPlace] = Field(default_factory=list)
    nearby_restaurants: List[NearbyPlace] = Field(default_factory=list)
    nearby_cafes: List[NearbyPlace] = Field(default_factory=list)
    nearby_attractions: List[NearbyPlace] = Field(default_factory=list)

    interesting_facts: List[str] = Field(default_factory=list)
    suggested_itinerary: List[str] = Field(default_factory=list)
    travel_tips: List[str] = Field(default_factory=list)
    photography_tips: List[str] = Field(default_factory=list)
    safety_tips: List[str] = Field(default_factory=list)
    emergency_contacts: dict = Field(default_factory=dict)  # {"police": "100", "ambulance": "108"}

    gallery_image_urls: List[str] = Field(default_factory=list)
    video_urls: List[str] = Field(default_factory=list)
    external_references: List[str] = Field(default_factory=list)
    faqs: List[FAQItem] = Field(default_factory=list)

    popularity_score: float = 0.0

    class Settings:
        name = "landmarks"
        indexes = [
            [("class_label", pymongo.ASCENDING)],
            [("state", pymongo.ASCENDING)],
        ]
