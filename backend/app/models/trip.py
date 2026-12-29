from datetime import date
from enum import Enum
from typing import List, Optional

import pymongo
from beanie import Indexed
from pydantic import BaseModel, Field

from app.models.base import TimestampedDocument


class TripStatus(str, Enum):
    DRAFT = "draft"
    PLANNED = "planned"
    ONGOING = "ongoing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class MealPlan(BaseModel):
    breakfast: Optional[str] = None
    lunch: Optional[str] = None
    dinner: Optional[str] = None


class DayPlan(BaseModel):
    day_number: int
    title: str
    morning_activities: List[str] = Field(default_factory=list)
    afternoon_activities: List[str] = Field(default_factory=list)
    evening_activities: List[str] = Field(default_factory=list)
    meals: MealPlan = Field(default_factory=MealPlan)
    night_stay: Optional[str] = None
    estimated_cost_inr: float = 0.0


class Trip(TimestampedDocument):
    user_id: Indexed(str)
    title: str
    destination: str
    origin: Optional[str] = None

    start_date: Optional[date] = None
    end_date: Optional[date] = None
    duration_days: int

    group_size: int = 1
    travel_type: str = "solo"  # solo | couple | family | friends | business
    budget_inr: float
    preferences: List[str] = Field(default_factory=list)  # e.g. ["adventure", "food", "history"]
    food_preference: Optional[str] = None  # veg | non-veg | any
    transportation_preference: Optional[str] = None
    hotel_preference: Optional[str] = None

    day_plans: List[DayPlan] = Field(default_factory=list)
    packing_checklist: List[str] = Field(default_factory=list)
    travel_tips: List[str] = Field(default_factory=list)
    safety_tips: List[str] = Field(default_factory=list)
    alternative_plans: List[str] = Field(default_factory=list)

    estimated_total_cost_inr: float = 0.0
    status: TripStatus = TripStatus.DRAFT
    generated_by_ai: bool = False
    raw_prompt: Optional[str] = None

    class Settings:
        name = "trips"
        indexes = [
            [("user_id", pymongo.ASCENDING)],
            [("status", pymongo.ASCENDING)],
            [("created_at", pymongo.DESCENDING)],
        ]
