from functools import lru_cache
from pathlib import Path

import pandas as pd

# datasets/hotels/hotel_bookings.csv is the public "Hotel Booking Demand" dataset — European
# booking records (hotel type, cancellation, lead time, ADR), not real Indian hotel listings.
# We use it for what it actually contains: generic booking-behavior benchmarks shown to users
# as trust/planning signals (e.g. "resort hotels have a lower cancellation rate"), not as a
# source of literal hotel names — the dataset has none.
CSV_PATH = Path(__file__).resolve().parent.parent.parent.parent / "datasets" / "hotels" / "hotel_bookings.csv"


@lru_cache(maxsize=1)
def _load_dataframe() -> pd.DataFrame:
    return pd.read_csv(CSV_PATH)


class HotelAnalyticsService:
    @staticmethod
    def get_demand_insights() -> dict:
        df = _load_dataframe()

        by_type = df.groupby("hotel").agg(
            cancellation_rate=("is_canceled", "mean"),
            avg_lead_time_days=("lead_time", "mean"),
            avg_adr=("adr", "mean"),
            avg_length_of_stay=("stays_in_week_nights", "mean"),
            total_bookings=("hotel", "count"),
        )

        top_meal_plan = df["meal"].value_counts().idxmax()
        top_market_segment = df["market_segment"].value_counts().idxmax()
        overall_cancellation_rate = float(df["is_canceled"].mean())

        return {
            "by_hotel_type": {
                hotel_type: {
                    "cancellation_rate": round(float(row["cancellation_rate"]), 4),
                    "avg_lead_time_days": round(float(row["avg_lead_time_days"]), 1),
                    "avg_price_proxy_inr": round(float(row["avg_adr"]) * 90, 2),  # ADR (EUR-ish) -> rough INR proxy
                    "avg_length_of_stay_nights": round(float(row["avg_length_of_stay"]), 1),
                    "total_bookings_analyzed": int(row["total_bookings"]),
                }
                for hotel_type, row in by_type.iterrows()
            },
            "overall_cancellation_rate": round(overall_cancellation_rate, 4),
            "most_common_meal_plan": top_meal_plan,
            "most_common_booking_channel": top_market_segment,
            "source": "Hotel Booking Demand dataset (aggregate booking-behavior benchmarks, not live inventory)",
        }

    @staticmethod
    def estimate_cancellation_risk(hotel_type: str, lead_time_days: int) -> float:
        """Rough risk score for 'book with confidence' UI hints: longer lead time correlates
        with higher cancellation probability in the source dataset."""
        df = _load_dataframe()
        subset = df[df["hotel"] == hotel_type]
        if subset.empty:
            return float(df["is_canceled"].mean())

        bucket = subset[(subset["lead_time"] >= max(0, lead_time_days - 30)) & (subset["lead_time"] <= lead_time_days + 30)]
        if bucket.empty:
            return float(subset["is_canceled"].mean())
        return round(float(bucket["is_canceled"].mean()), 4)
