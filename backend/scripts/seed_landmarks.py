"""Seed the `landmarks` collection with real data for every class the CNN is trained on.

Usage (from the backend/ directory, with the virtualenv active and MongoDB running):
    python scripts/seed_landmarks.py
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loguru import logger

from app.database.connection import close_mongo_connection, connect_to_mongo
from app.models.landmark import Landmark
from app.repositories.landmark_repository import LandmarkRepository

DATA_FILE = Path(__file__).parent / "seed_data" / "landmarks.json"


async def seed() -> None:
    await connect_to_mongo()

    records = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    logger.info(f"Loaded {len(records)} landmark records from {DATA_FILE.name}")

    inserted, updated = 0, 0
    for record in records:
        landmark = Landmark(**record)
        existing = await LandmarkRepository.get_by_class_label(landmark.class_label)
        await LandmarkRepository.upsert(landmark)
        if existing:
            updated += 1
        else:
            inserted += 1

    logger.info(f"Seed complete — inserted {inserted}, updated {updated} landmarks")
    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(seed())
