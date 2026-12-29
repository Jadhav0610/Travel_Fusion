import re

from app.schemas.trip_schema import TripPlanRequest

_TRAVEL_TYPE_KEYWORDS = {
    "romantic": "couple",
    "couple": "couple",
    "honeymoon": "couple",
    "family": "family",
    "kids": "family",
    "friends": "friends",
    "group": "friends",
    "solo": "solo",
    "alone": "solo",
    "business": "business",
    "work trip": "business",
}

_PREFERENCE_KEYWORDS = [
    "adventure", "trekking", "hiking", "beach", "nightlife", "food", "culinary",
    "history", "heritage", "temple", "religious", "spiritual", "nature", "wildlife",
    "shopping", "relaxation", "photography", "luxury", "budget", "backpacking",
]

_FOOD_KEYWORDS = {"veg": "veg", "vegetarian": "veg", "non-veg": "non-veg", "nonveg": "non-veg", "non vegetarian": "non-veg"}

_DAYS_PATTERN = re.compile(r"(\d+)\s*[- ]?\s*day", re.IGNORECASE)
_BUDGET_PATTERN = re.compile(r"(?:₹|rs\.?|inr)\s*([\d,]+)|under\s*₹?\s*([\d,]+)|budget of\s*₹?\s*([\d,]+)", re.IGNORECASE)
_GROUP_PATTERN = re.compile(r"(\d+)\s*(?:people|persons|travelers|travellers|members)", re.IGNORECASE)
# common Indian destinations recognised without needing a full NER model
_KNOWN_DESTINATIONS = [
    "goa", "rajasthan", "jaipur", "udaipur", "jodhpur", "kerala", "munnar", "alleppey",
    "manali", "shimla", "leh", "ladakh", "agra", "delhi", "mumbai", "kolkata", "chennai",
    "bangalore", "bengaluru", "hyderabad", "amritsar", "varanasi", "rishikesh", "haridwar",
    "darjeeling", "gangtok", "andaman", "ooty", "kodaikanal", "mysuru", "mysore", "hampi",
    "khajuraho", "pondicherry", "puducherry", "coorg", "spiti", "kashmir", "srinagar",
]


class TripPromptParser:
    """Rule-based extraction for the free-text trip planner input.

    This is a deterministic fallback that works with zero external dependencies.
    Once GEMINI_API_KEY is configured (Prompt 3), swap the body of `parse` for a
    Gemini function-calling extraction call — the TripPlanRequest contract stays
    the same, so nothing downstream needs to change.
    """

    @staticmethod
    def parse(prompt: str) -> TripPlanRequest:
        text = prompt.lower()

        destination = next((d.title() for d in _KNOWN_DESTINATIONS if d in text), None)
        if destination is None:
            # fall back to the first capitalized word run in the original prompt
            capitalized = re.findall(r"\b[A-Z][a-zA-Z]+\b", prompt)
            destination = capitalized[0] if capitalized else "India"

        days_match = _DAYS_PATTERN.search(text)
        duration_days = int(days_match.group(1)) if days_match else 3

        budget_match = _BUDGET_PATTERN.search(text)
        budget_inr = 15000.0
        if budget_match:
            raw = next(g for g in budget_match.groups() if g)
            budget_inr = float(raw.replace(",", ""))

        group_match = _GROUP_PATTERN.search(text)
        group_size = int(group_match.group(1)) if group_match else 1

        travel_type = "solo"
        for keyword, mapped in _TRAVEL_TYPE_KEYWORDS.items():
            if keyword in text:
                travel_type = mapped
                break
        if travel_type == "couple" and group_size == 1:
            group_size = 2
        if travel_type == "family" and group_size == 1:
            group_size = 4

        preferences = [kw for kw in _PREFERENCE_KEYWORDS if kw in text]

        food_preference = next((mapped for kw, mapped in _FOOD_KEYWORDS.items() if kw in text), None)

        return TripPlanRequest(
            destination=destination,
            duration_days=duration_days,
            budget_inr=budget_inr,
            group_size=group_size,
            travel_type=travel_type,
            preferences=preferences,
            food_preference=food_preference,
        )
