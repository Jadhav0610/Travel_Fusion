from pydantic import BaseModel, Field

from app.models.landmark import GeoPoint


class HotelCreateRequest(BaseModel):
    name: str
    city: str
    state: str
    location: GeoPoint
    price_per_night_inr: float = Field(gt=0)
    rating: float = Field(default=0.0, ge=0, le=5)
    hotel_type: list[str] = Field(default_factory=list)
    amenities: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    distance_from_center_km: float | None = None
    booking_url: str | None = None


class HotelUpdateRequest(BaseModel):
    price_per_night_inr: float | None = None
    rating: float | None = None
    is_available: bool | None = None
    amenities: list[str] | None = None


class HotelRecommendationQuery(BaseModel):
    city: str | None = None
    max_budget_inr: float | None = None
    min_rating: float | None = None
    travel_type: str | None = None  # matched against hotel_type list
