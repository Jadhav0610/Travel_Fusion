from functools import lru_cache
from pathlib import Path

import pandas as pd

CSV_PATH = Path(__file__).resolve().parent.parent.parent.parent / "datasets" / "budget" / "travel_cost_reference.csv"

COST_COLUMNS = [
    "hotel_per_night_inr",
    "food_per_day_inr",
    "local_transport_per_day_inr",
    "entry_tickets_per_day_inr",
    "shopping_per_day_inr",
    "miscellaneous_per_day_inr",
]


@lru_cache(maxsize=1)
def _load_dataframe() -> pd.DataFrame:
    return pd.read_csv(CSV_PATH)


class BudgetCalculatorService:
    """Estimates trip cost from a per-city, per-tier reference table of approximate daily costs.

    These are reasonable planning estimates, not verified live pricing — the same caveat any
    budget-planning app carries before it's wired to real hotel/transport rate APIs.
    """

    @staticmethod
    def _lookup_row(city: str, tier: str) -> dict:
        df = _load_dataframe()
        match = df[(df["city"].str.lower() == city.strip().lower()) & (df["tier"] == tier)]
        if match.empty:
            match = df[(df["city"] == "Default") & (df["tier"] == tier)]
        return match.iloc[0].to_dict()

    @staticmethod
    def estimate(destination: str, days: int, travelers: int, tier: str = "mid-range") -> dict:
        if tier not in ("budget", "mid-range", "luxury"):
            tier = "mid-range"
        row = BudgetCalculatorService._lookup_row(destination, tier)

        # hotel is booked per room per night (assume double occupancy -> rooms = ceil(travelers/2));
        # everything else scales per traveler per day
        rooms_needed = max(1, -(-travelers // 2))
        hotel_cost = row["hotel_per_night_inr"] * days * rooms_needed
        food_cost = row["food_per_day_inr"] * days * travelers
        transport_cost = row["local_transport_per_day_inr"] * days * travelers
        tickets_cost = row["entry_tickets_per_day_inr"] * days * travelers
        shopping_cost = row["shopping_per_day_inr"] * days * travelers
        misc_cost = row["miscellaneous_per_day_inr"] * days * travelers

        total = hotel_cost + food_cost + transport_cost + tickets_cost + shopping_cost + misc_cost

        return {
            "tier_used": tier,
            "hotel_cost_inr": round(hotel_cost, 2),
            "food_cost_inr": round(food_cost, 2),
            "transport_cost_inr": round(transport_cost, 2),
            "entry_tickets_cost_inr": round(tickets_cost, 2),
            "shopping_cost_inr": round(shopping_cost, 2),
            "miscellaneous_cost_inr": round(misc_cost, 2),
            "estimated_total_cost_inr": round(total, 2),
        }

    @staticmethod
    def get_hotel_price_estimate(city: str, tier: str = "mid-range") -> float:
        """Per-night estimate for a single room, reusing the same cost reference the Budget
        Planner uses — for tagging real (name/location) but pricing-less hotel data (e.g. from
        OpenStreetMap) with an honestly-labeled estimate rather than a fabricated exact price."""
        if tier not in ("budget", "mid-range", "luxury"):
            tier = "mid-range"
        row = BudgetCalculatorService._lookup_row(city, tier)
        return float(row["hotel_per_night_inr"])

    @staticmethod
    def suggest_tier_for_budget(destination: str, days: int, travelers: int, budget_inr: float) -> dict:
        """Tries luxury -> mid-range -> budget and returns the richest tier that fits, or 'budget' with a shortfall note."""
        for tier in ("luxury", "mid-range", "budget"):
            estimate = BudgetCalculatorService.estimate(destination, days, travelers, tier)
            if estimate["estimated_total_cost_inr"] <= budget_inr:
                return estimate
        return BudgetCalculatorService.estimate(destination, days, travelers, "budget")
