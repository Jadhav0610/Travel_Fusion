from typing import Optional

import pymongo
from pydantic import Field

from app.models.base import TimestampedDocument


class Budget(TimestampedDocument):
    user_id: str
    trip_id: Optional[str] = None
    destination: str
    days: int
    travelers: int
    total_budget_inr: float

    hotel_cost_inr: float = 0.0
    food_cost_inr: float = 0.0
    transport_cost_inr: float = 0.0
    entry_tickets_cost_inr: float = 0.0
    shopping_cost_inr: float = 0.0
    miscellaneous_cost_inr: float = 0.0

    estimated_total_cost_inr: float = 0.0
    remaining_budget_inr: float = 0.0
    suggestions: list[str] = Field(default_factory=list)

    class Settings:
        name = "budgets"
        indexes = [
            [("user_id", pymongo.ASCENDING)],
            [("trip_id", pymongo.ASCENDING)],
        ]
