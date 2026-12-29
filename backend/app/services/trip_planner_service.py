from app.models.hotel import Hotel
from app.models.landmark import Landmark
from app.models.recommendation import TouristPlace
from app.models.trip import DayPlan, MealPlan, Trip, TripStatus
from app.repositories.hotel_repository import HotelRepository
from app.repositories.trip_repository import TripRepository
from app.schemas.trip_schema import TripPlanRequest

# Typical Indian domestic-trip cost split; hotel gets the largest share since it recurs nightly.
BUDGET_SPLIT = {
    "hotel": 0.35,
    "food": 0.20,
    "transport": 0.15,
    "tickets": 0.15,
    "misc": 0.15,
}

MEAL_SUGGESTIONS = {
    "veg": {"breakfast": "South Indian / North Indian vegetarian breakfast", "lunch": "Thali (vegetarian)", "dinner": "Local vegetarian restaurant"},
    "non-veg": {"breakfast": "Regional breakfast with eggs/meat options", "lunch": "Non-vegetarian thali or local specialty", "dinner": "Local non-vegetarian restaurant"},
    "any": {"breakfast": "Hotel breakfast / local cafe", "lunch": "Local specialty restaurant", "dinner": "Popular local eatery"},
}

PACKING_BASE = ["Valid ID proof", "Phone charger and power bank", "Basic first-aid kit", "Reusable water bottle", "Cash and a couple of debit/credit cards"]
PACKING_BY_PREFERENCE = {
    "adventure": ["Trekking shoes", "Quick-dry clothing", "Rain jacket"],
    "trekking": ["Trekking shoes", "Backpack rain cover", "Energy snacks"],
    "beach": ["Swimwear", "Sunscreen", "Flip-flops", "Sunglasses"],
    "religious": ["Modest clothing covering shoulders/knees", "Scarf/head covering"],
    "temple": ["Modest clothing covering shoulders/knees"],
    "nature": ["Insect repellent", "Comfortable walking shoes"],
    "photography": ["Extra camera batteries/memory cards"],
}
PACKING_BY_SEASON_HINT = {
    "winter": ["Warm jacket", "Thermal wear"],
    "monsoon": ["Umbrella / raincoat", "Waterproof footwear"],
    "summer": ["Light cotton clothing", "Sunscreen", "Cap/hat"],
}


class TripPlannerService:
    @staticmethod
    async def _find_activities(destination: str, limit: int = 30) -> tuple[list[Landmark], list[TouristPlace]]:
        dest_title = destination.strip().title()
        landmarks = await Landmark.find(
            {"$or": [{"state": dest_title}, {"city": {"$regex": dest_title, "$options": "i"}}]}
        ).limit(limit).to_list()
        places = await TouristPlace.find(
            {"$or": [{"state": dest_title}, {"city": {"$regex": dest_title, "$options": "i"}}]}
        ).sort("-popularity").limit(limit).to_list()
        return landmarks, places

    @staticmethod
    async def _find_hotel_suggestion(destination: str, nightly_budget: float) -> tuple[str, Hotel | None]:
        hotels = await HotelRepository.recommend(city=destination.strip().title(), max_budget_inr=nightly_budget, limit=1)
        if hotels:
            hotel = hotels[0]
            return f"{hotel.name} ({hotel.city}) — approx ₹{hotel.price_per_night_inr:.0f}/night", hotel
        # No live inventory for this city yet — give an honest, budget-scaled suggestion instead of a fabricated name.
        tier = "budget" if nightly_budget < 2000 else "mid-range" if nightly_budget < 5000 else "premium"
        return f"A {tier} hotel near {destination.title()} city center (~₹{nightly_budget:.0f}/night budget)", None

    @staticmethod
    def _build_packing_checklist(preferences: list[str], best_season_hints: list[str]) -> list[str]:
        checklist = list(PACKING_BASE)
        for pref in preferences:
            checklist.extend(PACKING_BY_PREFERENCE.get(pref, []))
        for hint in best_season_hints:
            checklist.extend(PACKING_BY_SEASON_HINT.get(hint, []))
        # de-duplicate while preserving order
        seen = set()
        return [item for item in checklist if not (item in seen or seen.add(item))]

    @staticmethod
    async def generate_itinerary(user_id: str, request: TripPlanRequest, raw_prompt: str | None = None) -> Trip:
        landmarks, places = await TripPlannerService._find_activities(request.destination)
        activity_pool = [lm.name for lm in landmarks] + [p.name for p in places]
        if not activity_pool:
            activity_pool = [f"Explore central {request.destination.title()}", f"Local market and street food tour in {request.destination.title()}"]

        food_pref_key = request.food_preference if request.food_preference in MEAL_SUGGESTIONS else "any"
        meal_template = MEAL_SUGGESTIONS[food_pref_key]

        nightly_hotel_budget = (request.budget_inr * BUDGET_SPLIT["hotel"]) / request.duration_days
        hotel_suggestion, _ = await TripPlannerService._find_hotel_suggestion(request.destination, nightly_hotel_budget)

        per_day_budget = round(request.budget_inr / request.duration_days, 2)

        dest_title = request.destination.title()
        filler_activities = [
            f"Leisure time exploring local cafes and markets in {dest_title}",
            f"Free time to relax or revisit a favorite spot in {dest_title}",
            f"Optional short day trip to attractions near {dest_title}",
            f"Stroll through {dest_title}'s main bazaar / old town area",
            f"Sunset viewpoint or photography walk in {dest_title}",
        ]

        # Consume each named place at most once across the whole trip — once the pool of real,
        # specific attractions runs out, fall back to varied generic filler instead of repeating
        # the same named landmark on multiple days.
        pool_index = 0
        filler_index = 0

        def next_activity(label: str) -> str:
            nonlocal pool_index, filler_index
            if pool_index < len(activity_pool):
                item = activity_pool[pool_index]
                pool_index += 1
                return f"{label}: {item}"
            item = filler_activities[filler_index % len(filler_activities)]
            filler_index += 1
            return item

        day_plans: list[DayPlan] = []
        for day_num in range(1, request.duration_days + 1):
            day_plans.append(
                DayPlan(
                    day_number=day_num,
                    title=f"Day {day_num} in {dest_title}",
                    morning_activities=[next_activity("Visit")],
                    afternoon_activities=[next_activity("Explore")],
                    evening_activities=[next_activity("Leisure / sightseeing at")],
                    meals=MealPlan(**meal_template),
                    night_stay=hotel_suggestion,
                    estimated_cost_inr=per_day_budget,
                )
            )

        # Note: we deliberately don't infer climate/packing needs from a landmark's "best season to
        # visit" text — Nov-Feb is the recommended window for most of India regardless of whether the
        # destination is actually cold, so that signal would wrongly suggest thermal wear for a beach
        # trip to Goa. Packing stays scoped to explicit user preferences until we have real per-destination
        # climate data (Prompt 3 weather integration) to drive this safely.
        packing_checklist = TripPlannerService._build_packing_checklist(request.preferences, [])

        travel_tips = [
            f"Book {request.transportation_preference or 'transport'} tickets in advance for {request.destination.title()} to lock in better fares.",
            "Keep a digital and physical copy of your ID and hotel booking confirmation.",
            f"Your daily budget works out to roughly ₹{per_day_budget:.0f} — track expenses against this as you go.",
        ]
        safety_tips = [
            "Share your itinerary with a family member or friend.",
            "Keep local emergency numbers handy: Police 100, Ambulance 108, Tourist Helpline 1363.",
            "Use registered taxis/ride-hailing apps rather than unmarked vehicles late at night.",
        ]
        alternative_plans = [
            f"Extend by a day to add a slower-paced exploration of {request.destination.title()}'s surroundings.",
            "Swap one sightseeing day for a full free/leisure day if the pace feels rushed.",
        ]

        trip = Trip(
            user_id=user_id,
            title=f"{request.duration_days}-Day {request.destination.title()} Trip",
            destination=request.destination.title(),
            origin=request.origin,
            start_date=request.start_date,
            duration_days=request.duration_days,
            group_size=request.group_size,
            travel_type=request.travel_type,
            budget_inr=request.budget_inr,
            preferences=request.preferences,
            food_preference=request.food_preference,
            transportation_preference=request.transportation_preference,
            hotel_preference=request.hotel_preference,
            day_plans=day_plans,
            packing_checklist=packing_checklist,
            travel_tips=travel_tips,
            safety_tips=safety_tips,
            alternative_plans=alternative_plans,
            estimated_total_cost_inr=request.budget_inr,
            status=TripStatus.PLANNED,
            generated_by_ai=True,
            raw_prompt=raw_prompt,
        )
        return await TripRepository.create(trip)
