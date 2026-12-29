"""Import every hotel, restaurant, hospital, petrol pump and attraction in India from OpenStreetMap.

Downloads one state at a time from the public Overpass API, assigns each place to its nearest OSM
city/town (OSM's addr:city tag is missing on most Indian POIs, so it can't be used for city-wise
grouping), and upserts into:
  - `places`  — all five categories, powering the Explore map and the Navigation "nearby" search
  - `hotels`  — named hotels only, so the Hotels page has listings for every city. OSM has no
                pricing, so these get the same honestly-flagged per-city *estimate* that
                HotelService already uses for OSM hotels (price_is_estimated=True).

Raw Overpass responses are cached in datasets/osm_places/raw/ so a re-run (or a crash halfway)
doesn't re-download states it already has. Use --refresh to force a fresh download.

Usage (from the backend/ directory):
    ./.venv/Scripts/python.exe scripts/import_osm_places.py               # all states
    ./.venv/Scripts/python.exe scripts/import_osm_places.py --states IN-KA IN-GA
    ./.venv/Scripts/python.exe scripts/import_osm_places.py --refresh

Data © OpenStreetMap contributors, ODbL.
"""

import argparse
import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loguru import logger
from pymongo import UpdateOne

from app.database.connection import close_mongo_connection, connect_to_mongo
from app.models.hotel import Hotel
from app.models.place import Place
from app.services.budget_calculator_service import BudgetCalculatorService

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
USER_AGENT = "TravelFusion/1.0 (educational travel-planning project)"
RAW_DIR = Path(__file__).resolve().parent.parent.parent / "datasets" / "osm_places" / "raw"

HOTEL_TYPES = ("hotel", "guest_house", "motel", "hostel", "resort")
ATTRACTION_TYPES = ("attraction", "museum", "viewpoint", "zoo", "theme_park")


def categorize(tags: dict) -> tuple[str, str] | None:
    tourism, amenity = tags.get("tourism"), tags.get("amenity")
    if tourism in HOTEL_TYPES:
        return "hotel", tourism
    if amenity == "restaurant":
        return "restaurant", amenity
    if amenity == "hospital":
        return "hospital", amenity
    if amenity == "fuel":
        return "petrol_pump", amenity
    if tourism in ATTRACTION_TYPES:
        return "attraction", tourism
    return None


def pick_name(tags: dict) -> str | None:
    return (tags.get("name:en") or tags.get("name") or "").strip() or None


def build_address(tags: dict) -> str | None:
    if tags.get("addr:full"):
        return tags["addr:full"]
    street = " ".join(p for p in (tags.get("addr:housenumber"), tags.get("addr:street")) if p)
    parts = [street, tags.get("addr:suburb"), tags.get("addr:city"), tags.get("addr:postcode")]
    joined = ", ".join(p for p in parts if p)
    return joined or None


def parse_stars(value: str | None) -> float | None:
    if not value:
        return None
    try:
        stars = float(value.strip().upper().rstrip("S"))
    except ValueError:
        return None
    return stars if 0 < stars <= 5 else None


def overpass(query: str, timeout: int = 600) -> dict:
    last_error = None
    for attempt in range(4):
        for url in OVERPASS_URLS:
            try:
                resp = httpx.post(url, data={"data": query}, headers={"User-Agent": USER_AGENT}, timeout=timeout + 60)
                if resp.status_code == 200:
                    return resp.json()
                last_error = f"{url} -> HTTP {resp.status_code}"
            except (httpx.HTTPError, json.JSONDecodeError) as exc:
                last_error = f"{url} -> {exc!r}"
            logger.warning(f"Overpass attempt failed: {last_error}")
        time.sleep(30 * (attempt + 1))  # public servers rate-limit; back off before the next round
    raise RuntimeError(f"Overpass failed after retries: {last_error}")


def fetch_states() -> list[dict]:
    cache = RAW_DIR / "_states.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    data = overpass(
        """[out:json][timeout:180];
        area["ISO3166-1"="IN"]["admin_level"="2"]->.in;
        rel(area.in)["boundary"="administrative"]["admin_level"="4"];
        out tags;""",
        timeout=180,
    )
    states = []
    for el in data["elements"]:
        tags = el.get("tags", {})
        iso = tags.get("ISO3166-2", "")
        if not iso.startswith("IN-"):
            continue  # neighbouring countries' provinces that share a border way with India
        states.append({"iso": iso, "name": tags.get("name:en") or tags["name"], "area_id": 3600000000 + el["id"]})
    states.sort(key=lambda s: s["iso"])
    cache.write_text(json.dumps(states, indent=1, ensure_ascii=False), encoding="utf-8")
    return states


def fetch_state_raw(state: dict, refresh: bool) -> dict:
    cache = RAW_DIR / f"{state['iso']}.json"
    if cache.exists() and not refresh:
        return json.loads(cache.read_text(encoding="utf-8"))
    hotel_re = "|".join(HOTEL_TYPES)
    attraction_re = "|".join(ATTRACTION_TYPES)
    query = f"""[out:json][timeout:600];
    area(id:{state['area_id']})->.s;
    node["place"~"^(city|town)$"]["name"](area.s);
    out qt;  // body (not just tags) so town nodes carry lat/lon
    (
      nwr["tourism"~"^({hotel_re})$"](area.s);
      nwr["amenity"~"^(restaurant|hospital|fuel)$"](area.s);
      nwr["tourism"~"^({attraction_re})$"](area.s);
    );
    out center tags qt;"""
    data = overpass(query)
    cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def coords_of(el: dict) -> tuple[float, float] | None:
    if "lat" in el:
        return el["lat"], el["lon"]
    if "center" in el:
        return el["center"]["lat"], el["center"]["lon"]
    return None


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


async def import_state(state: dict, refresh: bool) -> dict:
    data = fetch_state_raw(state, refresh)
    elements = data.get("elements", [])

    towns = [el for el in elements if el.get("tags", {}).get("place") in ("city", "town") and "lat" in el]
    if not towns:
        logger.warning(f"{state['iso']}: no cities/towns found — places will be grouped under the state name")
    town_names = [pick_name(t["tags"]) or state["name"] for t in towns]
    town_lat = np.array([t["lat"] for t in towns])
    town_lon = np.array([t["lon"] for t in towns])

    now = datetime.now(timezone.utc)
    place_ops, hotel_ops = [], []
    counts: dict[str, int] = {}
    price_cache: dict[str, float] = {}

    for el in elements:
        tags = el.get("tags", {})
        cat = categorize(tags)
        pos = coords_of(el)
        if cat is None or pos is None:
            continue
        category, subtype = cat
        lat, lon = pos

        if towns:
            dists = haversine_km(lat, lon, town_lat, town_lon)
            idx = int(np.argmin(dists))
            city, dist_km = town_names[idx], round(float(dists[idx]), 2)
        else:
            city, dist_km = state["name"], None

        osm_id = f"{el['type']}/{el['id']}"
        osm_url = f"https://www.openstreetmap.org/{osm_id}"
        name = pick_name(tags)
        address = build_address(tags)
        stars = parse_stars(tags.get("stars"))

        doc = {
            "osm_id": osm_id,
            "name": name,
            "category": category,
            "subtype": subtype,
            "city": city,
            "state": state["name"],
            "distance_to_city_km": dist_km,
            "location": {"type": "Point", "coordinates": [lon, lat]},
            "latitude": lat,
            "longitude": lon,
            "address": address,
            "phone": tags.get("phone") or tags.get("contact:phone"),
            "website": tags.get("website") or tags.get("contact:website"),
            "opening_hours": tags.get("opening_hours"),
            "cuisine": tags.get("cuisine"),
            "stars": stars,
            "brand": tags.get("brand"),
            "osm_url": osm_url,
            "updated_at": now,
        }
        place_ops.append(UpdateOne({"osm_id": osm_id}, {"$set": doc, "$setOnInsert": {"created_at": now}}, upsert=True))
        counts[category] = counts.get(category, 0) + 1

        if category == "hotel" and name:
            if city not in price_cache:
                price_cache[city] = BudgetCalculatorService.get_hotel_price_estimate(city)
            hotel_ops.append(
                UpdateOne(
                    {"osm_url": osm_url},
                    {
                        "$set": {
                            "name": name,
                            "city": city,
                            "state": state["name"],
                            "location": {"latitude": lat, "longitude": lon},
                            "address": address,
                            "stars": stars,
                            "distance_from_center_km": dist_km,
                            "source": "openstreetmap",
                            "updated_at": now,
                        },
                        "$setOnInsert": {
                            "price_per_night_inr": price_cache[city],
                            "price_is_estimated": True,
                            "rating": 0.0,  # guest rating — only Travel Fusion reviews set this
                            "review_count": 0,
                            "hotel_type": [],
                            "amenities": [],
                            "image_urls": [],
                            "is_available": True,
                            "booking_url": tags.get("website"),
                            "created_at": now,
                        },
                    },
                    upsert=True,
                )
            )

    places_col = Place.get_motor_collection()
    hotels_col = Hotel.get_motor_collection()
    for i in range(0, len(place_ops), 2000):
        await places_col.bulk_write(place_ops[i : i + 2000], ordered=False)
    for i in range(0, len(hotel_ops), 2000):
        await hotels_col.bulk_write(hotel_ops[i : i + 2000], ordered=False)

    logger.info(f"{state['iso']} {state['name']}: {sum(counts.values())} places {counts}, {len(towns)} towns")
    return counts


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--states", nargs="*", help="ISO codes like IN-KA (default: all states/UTs)")
    parser.add_argument("--refresh", action="store_true", help="re-download states even if cached")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    states = fetch_states()
    if args.states:
        wanted = {s.upper() for s in args.states}
        states = [s for s in states if s["iso"] in wanted]
    logger.info(f"Importing {len(states)} states/UTs: {', '.join(s['iso'] for s in states)}")

    await connect_to_mongo()
    totals: dict[str, int] = {}
    failed = []
    try:
        for n, state in enumerate(states, 1):
            logger.info(f"[{n}/{len(states)}] {state['iso']} {state['name']}")
            try:
                counts = await import_state(state, args.refresh)
            except Exception as exc:  # one bad state shouldn't sink the whole all-India run
                logger.error(f"{state['iso']} failed: {exc!r}")
                failed.append(state["iso"])
                continue
            for k, v in counts.items():
                totals[k] = totals.get(k, 0) + v
    finally:
        await close_mongo_connection()

    logger.info(f"Done. Totals: {totals} (sum {sum(totals.values())})")
    if failed:
        logger.warning(f"Failed states (re-run with --states {' '.join(failed)}): {failed}")


if __name__ == "__main__":
    asyncio.run(main())
