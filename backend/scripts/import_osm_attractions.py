"""Import named tourist sights across all of India from OpenStreetMap into `tourist_places`.

Covers forts, palaces, ruins, monuments, museums, galleries, waterfalls, beaches, caves, hot springs,
viewpoints, national parks, nature reserves, zoos, theme/water parks, notable places of worship (only
those with a Wikidata entry — India has hundreds of thousands of local shrines), and anything OSM
tags as a tourist attraction or heritage site.

Popularity (0-100) for these places is a *documentation score*, not visitor numbers (nobody publishes
those for most Indian sights): 25 + 15*log2(1 + n), where n is how many Wikipedia language editions
have an article about the place (looked up on Wikidata, cached). Places at or below
TourismService.HIDDEN_GEM_POPULARITY_CEILING (55, i.e. 3 or fewer Wikipedias) are "hidden gems":
genuine sights that few sources write about yet.

Each place is assigned to its nearest OSM city/town, like scripts/import_osm_places.py (which this
reuses for downloading, retries and state lists). Raw downloads are cached in
datasets/osm_places/raw/attractions/.

Usage (from the backend/ directory, database running):
    ./.venv/Scripts/python.exe scripts/import_osm_attractions.py              # all states/UTs
    ./.venv/Scripts/python.exe scripts/import_osm_attractions.py --states IN-KL IN-GA
    ./.venv/Scripts/python.exe scripts/import_osm_attractions.py --refresh

Data © OpenStreetMap contributors, ODbL.
"""

import argparse
import asyncio
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from loguru import logger
from pymongo import UpdateOne

from app.database.connection import close_mongo_connection, connect_to_mongo
from app.models.recommendation import TouristPlace
from import_osm_places import RAW_DIR, USER_AGENT, coords_of, fetch_states, haversine_km, overpass, pick_name

CACHE_DIR = RAW_DIR / "attractions"
NON_WIKIPEDIA_SITES = {"commonswiki", "specieswiki", "metawiki", "wikidatawiki", "mediawikiwiki", "sourceswiki"}

NATURAL_KINDS = ("waterfall", "beach", "cave_entrance", "hot_spring")
HISTORIC_KINDS = ("fort", "castle", "palace", "ruins", "archaeological_site", "monument", "city_gate", "tomb", "monastery")


def classify(tags: dict) -> tuple[str, str] | None:
    tourism, historic, natural, leisure = tags.get("tourism"), tags.get("historic"), tags.get("natural"), tags.get("leisure")
    if tourism in ("museum", "gallery", "aquarium"):
        return "museum", tourism
    if tags.get("amenity") == "place_of_worship":
        religion = tags.get("religion")
        return "religious", f"{religion} place of worship" if religion else "place of worship"
    if historic:
        return "historical", historic
    if tourism == "theme_park" or leisure == "water_park":
        return "adventure", tourism or leisure
    if tags.get("waterway") == "waterfall":
        return "nature", "waterfall"
    if natural in NATURAL_KINDS or natural == "peak":
        return "nature", natural
    if tags.get("boundary") == "national_park":
        return "nature", "national_park"
    if leisure == "nature_reserve":
        return "nature", "nature_reserve"
    if tourism == "zoo":
        return "nature", "zoo"
    if tourism == "viewpoint":
        return "nature", "viewpoint"
    if tags.get("heritage"):
        return "historical", "heritage site"
    if tourism == "attraction":
        return "sightseeing", "attraction"
    return None


def documentation_score(tags: dict, sitelinks: dict[str, int]) -> float:
    """25 + 15*log2(1 + n), n = number of Wikipedia language editions with an article on the place
    (from Wikidata). 0 articles -> 25, 1 -> 40, 3 -> 55 (hidden-gem ceiling), 7 -> 70, 31+ -> 100.
    Places without a Wikidata link count a bare `wikipedia` tag as one article."""
    n = sitelinks.get(tags.get("wikidata", ""), 0)
    if n == 0 and tags.get("wikipedia"):
        n = 1
    score = 25 + 15 * math.log2(1 + n)
    if n == 0 and tags.get("heritage"):
        score += 10  # officially listed heritage site with no article yet — still a gem, but rank it up
    return float(round(min(score, 100), 1))


def _atomic_write(path: Path, data: dict) -> None:
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)


def fetch_sitelinks(qids: set[str]) -> dict[str, int]:
    """Number of Wikipedia articles (any language) per Wikidata item, cached across runs."""
    cache_file = CACHE_DIR / "_wikidata_sitelinks.json"
    try:
        cache: dict[str, int] = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    except (ValueError, OSError):
        cache = {}  # another importer was mid-write; just re-fetch what's needed
    missing = sorted(q for q in qids if q not in cache and q.startswith("Q") and q[1:].isdigit())
    for i in range(0, len(missing), 50):
        batch = missing[i : i + 50]
        for attempt in range(4):
            try:
                resp = httpx.get(
                    "https://www.wikidata.org/w/api.php",
                    params={"action": "wbgetentities", "ids": "|".join(batch), "props": "sitelinks", "format": "json"},
                    headers={"User-Agent": USER_AGENT},
                    timeout=60,
                )
                resp.raise_for_status()
                entities = resp.json().get("entities", {})
                break
            except (httpx.HTTPError, ValueError) as exc:
                logger.warning(f"Wikidata batch failed ({exc!r}), retrying")
                time.sleep(5 * (attempt + 1))
        else:
            continue  # leave these uncached; they score as 0 articles this run
        for qid in batch:
            links = entities.get(qid, {}).get("sitelinks", {}) or {}
            cache[qid] = sum(1 for site in links if site.endswith("wiki") and site not in NON_WIKIPEDIA_SITES)
        if i % 1000 == 0:
            _atomic_write(cache_file, cache)
    _atomic_write(cache_file, cache)
    return cache


def wikipedia_url(value: str | None) -> str | None:
    if not value or ":" not in value:
        return None
    lang, title = value.split(":", 1)
    if not lang.isalpha() or len(lang) > 3:
        return None
    return f"https://{lang}.wikipedia.org/wiki/{quote(title.strip().replace(' ', '_'))}"


def fetch_state_raw(state: dict, refresh: bool) -> dict:
    cache = CACHE_DIR / f"{state['iso']}.json"
    if cache.exists() and not refresh:
        return json.loads(cache.read_text(encoding="utf-8"))
    historic_re = "|".join(HISTORIC_KINDS)
    natural_re = "|".join(NATURAL_KINDS)
    query = f"""[out:json][timeout:600];
    area(id:{state['area_id']})->.s;
    node["place"~"^(city|town)$"]["name"](area.s);
    out qt;
    (
      nwr["tourism"~"^(attraction|viewpoint|museum|gallery|zoo|theme_park|aquarium)$"]["name"](area.s);
      nwr["historic"~"^({historic_re})$"]["name"](area.s);
      nwr["historic"]["wikidata"]["name"](area.s);
      nwr["natural"~"^({natural_re})$"]["name"](area.s);
      nwr["natural"="peak"]["wikidata"]["name"](area.s);
      nwr["waterway"="waterfall"]["name"](area.s);
      nwr["leisure"~"^(nature_reserve|water_park)$"]["name"](area.s);
      nwr["boundary"="national_park"]["name"](area.s);
      nwr["amenity"="place_of_worship"]["wikidata"]["name"](area.s);
      nwr["heritage"]["name"](area.s);
    );
    out center tags qt;"""
    data = overpass(query)
    cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


async def import_state(state: dict, refresh: bool) -> dict:
    elements = fetch_state_raw(state, refresh).get("elements", [])
    towns = [el for el in elements if el.get("tags", {}).get("place") in ("city", "town") and "lat" in el]
    town_names = [pick_name(t["tags"]) or state["name"] for t in towns]
    town_lat = np.array([t["lat"] for t in towns])
    town_lon = np.array([t["lon"] for t in towns])

    sitelinks = fetch_sitelinks({el["tags"]["wikidata"] for el in elements if el.get("tags", {}).get("wikidata")})

    now = datetime.now(timezone.utc)
    ops, counts, gems = [], {}, 0
    for el in elements:
        tags = el.get("tags", {})
        if tags.get("place"):
            continue
        cls = classify(tags)
        pos = coords_of(el)
        name = pick_name(tags)
        if cls is None or pos is None or not name:
            continue
        category, kind = cls
        lat, lon = pos
        if towns:
            dists = haversine_km(lat, lon, town_lat, town_lon)
            city = town_names[int(np.argmin(dists))]
        else:
            city = state["name"]

        osm_id = f"{el['type']}/{el['id']}"
        popularity = documentation_score(tags, sitelinks)
        gems += popularity <= 55
        doc = {
            "name": name,
            "state": state["name"],
            "city": city,
            "location": {"latitude": lat, "longitude": lon},
            "category": category,
            "kind": kind.replace("_", " "),
            "description": tags.get("description:en") or tags.get("description"),
            "popularity": popularity,
            "source": "openstreetmap",
            "osm_id": osm_id,
            "osm_url": f"https://www.openstreetmap.org/{osm_id}",
            "wikipedia_url": wikipedia_url(tags.get("wikipedia")),
            "website": tags.get("website") or tags.get("contact:website"),
            "updated_at": now,
        }
        ops.append(
            UpdateOne(
                {"osm_id": osm_id},
                {"$set": doc, "$setOnInsert": {"created_at": now, "image_urls": [], "best_time_to_visit": None}},
                upsert=True,
            )
        )
        counts[category] = counts.get(category, 0) + 1

    col = TouristPlace.get_motor_collection()
    for i in range(0, len(ops), 2000):
        await col.bulk_write(ops[i : i + 2000], ordered=False)
    logger.info(f"{state['iso']} {state['name']}: {len(ops)} attractions ({gems} hidden gems) {counts}")
    return counts


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--states", nargs="*", help="ISO codes like IN-KL (default: all states/UTs)")
    parser.add_argument("--refresh", action="store_true", help="re-download states even if cached")
    args = parser.parse_args()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    states = fetch_states()
    if args.states:
        wanted = {s.upper() for s in args.states}
        states = [s for s in states if s["iso"] in wanted]
    logger.info(f"Importing attractions for {len(states)} states/UTs")

    await connect_to_mongo()
    totals: dict[str, int] = {}
    failed = []
    try:
        for n, state in enumerate(states, 1):
            logger.info(f"[{n}/{len(states)}] {state['iso']} {state['name']}")
            try:
                counts = await import_state(state, args.refresh)
            except Exception as exc:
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
