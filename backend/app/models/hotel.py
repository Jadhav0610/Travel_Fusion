from typing import List, Optional

import pymongo
from pydantic import Field

from app.models.base import TimestampedDocument
from app.models.landmark import GeoPoint


class Hotel(TimestampedDocument):
    name: str
    city: str
    state: str
    location: GeoPoint

    price_per_night_inr: float
    # `rating` is the guest rating (average of visible Travel Fusion reviews, kept in sync by
    # ReviewService; admin-curated hotels may set it directly). `stars` is the official hotel
    # classification (1-5) from OpenStreetMap's `stars` tag — a different thing, never mixed in.
    rating: float = 0.0
    review_count: int = 0
    stars: Optional[float] = None

    hotel_type: List[str] = Field(default_factory=list)  # family | business | luxury | solo | backpacker | couple
    amenities: List[str] = Field(default_factory=list)
    image_urls: List[str] = Field(default_factory=list)

    distance_from_center_km: Optional[float] = None
    is_available: bool = True
    booking_url: Optional[str] = None
    address: Optional[str] = None
    osm_url: Optional[str] = None

    # provenance — "curated" hotels are admin-added with real, verified pricing; "openstreetmap"
    # ones are real properties auto-populated from OSM with an *estimated* nightly price (see
    # HotelOsmService), never a live quote
    source: str = "curated"
    price_is_estimated: bool = False

    # denormalized aggregate sourced from the Hotel Booking Demand dataset
    historical_cancellation_rate: Optional[float] = None
    avg_length_of_stay: Optional[float] = None

    class Settings:
        name = "hotels"
        indexes = [
            [("city", pymongo.ASCENDING)],
            [("state", pymongo.ASCENDING), ("city", pymongo.ASCENDING)],
            [("rating", pymongo.DESCENDING), ("review_count", pymongo.DESCENDING), ("stars", pymongo.DESCENDING)],
            [("price_per_night_inr", pymongo.ASCENDING)],
            [("rating", pymongo.DESCENDING)],
            [("name", pymongo.TEXT)],
        ]
