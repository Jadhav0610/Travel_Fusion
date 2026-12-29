"""Seed the `tourist_places` collection from the Tourism datasets.

Sources used:
  - datasets/tourism/destinations.csv                     (5 unique named destinations, deduped from 1000 rows)
  - datasets/tourism/kerala_karnataka_districts_tourism.csv (720 real named places across Kerala & Karnataka)

`tourism_dataset.csv` is intentionally NOT used here — its "Location" column contains
randomly generated strings (e.g. "kuBZRkVsAR"), not real place names, so seeding from
it would put garbage into user-facing listings.

Usage (from the backend/ directory):
    python scripts/seed_tourist_places.py
"""

import asyncio
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loguru import logger

from app.database.connection import close_mongo_connection, connect_to_mongo
from app.models.recommendation import TouristPlace
from app.repositories.tourist_place_repository import TouristPlaceRepository

DATASETS_DIR = Path(__file__).resolve().parent.parent.parent / "datasets" / "tourism"

# Already covered as full Landmark documents — skip to avoid a confusing duplicate listing.
SKIP_NAMES = {"taj mahal"}

DISTRICT_TO_STATE = {
    "alappuzha": "Kerala", "ernakulam": "Kerala", "idukki": "Kerala", "kannur": "Kerala",
    "kasaragod": "Kerala", "kochi": "Kerala", "kollam": "Kerala", "kottayam": "Kerala",
    "kozhikode": "Kerala", "malappuram": "Kerala", "munnar": "Kerala", "palakkad": "Kerala",
    "pathanamthitta": "Kerala", "thiruvananthapuram": "Kerala", "thrissur": "Kerala", "wayanad": "Kerala",
    "chikkaballapur": "Karnataka", "hassan": "Karnataka", "kalaburagi": "Karnataka",
    "mandya": "Karnataka", "uttar_kannada": "Karnataka", "bengaluru": "Karnataka",
    "coorg": "Karnataka", "hampi": "Karnataka", "mangaluru": "Karnataka", "mysuru": "Karnataka",
}

CATEGORY_KEYWORDS = [
    ("religious", ["temple", "church", "mosque", "shrine", "basilica", "math", "ashram"]),
    ("museum", ["museum", "gallery"]),
    ("shopping", ["market", "bazaar", "mall"]),
    ("nightlife", ["pub", "nightlife", "club"]),
    ("adventure", ["trek", "rappelling", "surfing", "paragliding", "rafting", "adventure", "climbing", "zip"]),
    ("nature", ["beach", "backwater", "lake", "waterfall", "hill", "valley", "wildlife", "sanctuary",
                "national park", "forest", "island", "garden", "dam"]),
]


def infer_category(text: str) -> str:
    text_lower = text.lower()
    for category, keywords in CATEGORY_KEYWORDS:
        if any(kw in text_lower for kw in keywords):
            return category
    return "historical"


async def seed_from_destinations_csv() -> int:
    path = DATASETS_DIR / "destinations.csv"
    seen: dict[tuple[str, str], TouristPlace] = {}

    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = row["Name"].strip()
            if name.lower() in SKIP_NAMES:
                continue
            state = row["State"].strip()
            key = (name, state)
            # source column is 0-10; rescale to the same 0-100 popularity scale used everywhere else
            popularity = float(row["Popularity"]) * 10
            if key in seen:
                # dataset repeats each destination ~200x with noisy popularity — keep a running average
                existing = seen[key]
                existing.popularity = round((existing.popularity + popularity) / 2, 2)
                continue
            seen[key] = TouristPlace(
                name=name,
                state=state,
                city=state,
                category=infer_category(row["Type"]),
                description=f"A popular {row['Type'].lower()} destination in {state}.",
                popularity=round(popularity, 2),
                best_time_to_visit=row["BestTimeToVisit"].strip(),
            )

    for place in seen.values():
        await TouristPlaceRepository.upsert(place)
    return len(seen)


async def seed_from_kerala_karnataka_csv() -> int:
    path = DATASETS_DIR / "kerala_karnataka_districts_tourism.csv"
    count = 0

    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = row["Name of the Place"].strip()
            district = row["District"].strip()
            famous_for = row["Famous_For"].strip()
            activities = row["Activities"].strip()
            state = DISTRICT_TO_STATE.get(district.lower(), "Kerala")

            place = TouristPlace(
                name=name,
                state=state,
                city=district,
                category=infer_category(f"{famous_for} {activities}"),
                description=famous_for,
                popularity=50.0,  # dataset has no popularity score; neutral baseline, refined later by real reviews
                best_time_to_visit=None,
            )
            await TouristPlaceRepository.upsert(place)
            count += 1

    return count


async def seed() -> None:
    await connect_to_mongo()

    n1 = await seed_from_destinations_csv()
    logger.info(f"Seeded {n1} places from destinations.csv")

    n2 = await seed_from_kerala_karnataka_csv()
    logger.info(f"Seeded {n2} places from kerala_karnataka_districts_tourism.csv")

    total = await TouristPlace.find_all().count()
    logger.info(f"Seed complete — {total} tourist places now in the database")

    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(seed())
