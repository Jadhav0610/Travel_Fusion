from pydantic import BaseModel, Field


class BudgetEstimateRequest(BaseModel):
    destination: str
    days: int = Field(gt=0, le=60)
    travelers: int = Field(gt=0, le=50)
    total_budget_inr: float = Field(gt=0)
    tier: str | None = None  # budget | mid-range | luxury — if omitted, we pick the richest tier that fits
    trip_id: str | None = None
