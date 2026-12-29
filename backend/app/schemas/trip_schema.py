from datetime import date

from pydantic import BaseModel, Field


class TripPlanRequest(BaseModel):
    destination: str
    duration_days: int = Field(gt=0, le=30)
    budget_inr: float = Field(gt=0)
    group_size: int = Field(default=1, gt=0)
    travel_type: str = "solo"  # solo | couple | family | friends | business
    preferences: list[str] = Field(default_factory=list)  # e.g. ["adventure", "food", "history"]
    food_preference: str | None = None  # veg | non-veg | any
    transportation_preference: str | None = None
    hotel_preference: str | None = None
    origin: str | None = None
    start_date: date | None = None


class TripPromptRequest(BaseModel):
    """Free-form natural-language trip request, e.g. 'I want a romantic 3-day Goa trip under ₹15,000.'"""

    prompt: str = Field(min_length=5, max_length=500)


class TripUpdateRequest(BaseModel):
    title: str | None = None
    status: str | None = None
