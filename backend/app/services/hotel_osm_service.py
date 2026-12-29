"""
Real hotel data source for the Hotels page, chosen deliberately over paid/partner-gated APIs
(Booking.com, Amadeus) — OpenStreetMap needs no key/signup and returns real, verifiable hotel
names and locations. It has no pricing or availability data, so prices shown from this source
are clearly flagged as estimates (from the same per-city cost reference used by the Budget
Planner), never presented as a live quote.
"""

import httpx

from app.core.exceptions import ExternalServiceException

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "TravelFusion/1.0 (educational travel-planning project)"


class HotelOsmService:
    @staticmethod
    async def resolve_state(area_name: str) -> str:
        """Looks up the real administrative state for a searched city/area via Nominatim
        (OSM's geocoder) — falls back to echoing the search term if the lookup fails, rather
        than guessing."""
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    NOMINATIM_URL,
                    params={"q": area_name, "format": "jsonv2", "addressdetails": 1, "limit": 1},
                    headers={"User-Agent": USER_AGENT},
                )
            if resp.status_code == 200 and resp.json():
                address = resp.json()[0].get("address", {})
                return address.get("state") or area_name
        except httpx.HTTPError:
            pass
        return area_name

    @staticmethod
    async def _geocode_bbox(area_name: str) -> tuple[float, float, float, float] | None:
        """(south, north, west, east) bounding box of the searched city/area via Nominatim."""
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    NOMINATIM_URL,
                    params={"q": area_name, "format": "jsonv2", "countrycodes": "in", "limit": 1},
                    headers={"User-Agent": USER_AGENT},
                )
            if resp.status_code == 200 and resp.json():
                s, n, w, e = (float(v) for v in resp.json()[0]["boundingbox"])
                return s, n, w, e
        except (httpx.HTTPError, KeyError, ValueError):
            pass
        return None

    @staticmethod
    async def _search_nominatim_hotels(bbox: tuple[float, float, float, float], limit: int) -> list[dict]:
        south, north, west, east = bbox
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(
                    NOMINATIM_URL,
                    params={
                        "q": "hotel",
                        "format": "jsonv2",
                        "addressdetails": 1,
                        "viewbox": f"{west},{north},{east},{south}",
                        "bounded": 1,
                        "limit": min(limit, 40),
                    },
                    headers={"User-Agent": USER_AGENT},
                )
        except httpx.HTTPError as exc:
            raise ExternalServiceException(f"Hotel lookup is unreachable: {exc!r}")
        if resp.status_code != 200:
            raise ExternalServiceException(f"Nominatim error: {resp.status_code}")

        results = []
        for el in resp.json():
            if el.get("category") != "tourism" or el.get("type") not in ("hotel", "guest_house", "resort", "hostel"):
                continue
            name = el.get("name")
            if not name:
                continue
            parts = [p.strip() for p in el.get("display_name", "").split(",")]
            address = ", ".join(parts[1:4]) or None
            results.append(
                {
                    "name": name,
                    "latitude": float(el["lat"]),
                    "longitude": float(el["lon"]),
                    "stars": None,
                    "address": address,
                    "osm_url": f"https://www.openstreetmap.org/{el['osm_type']}/{el['osm_id']}",
                }
            )
        return results

    @staticmethod
    async def search_real_hotels(area_name: str, limit: int = 20) -> list[dict]:
        bbox = await HotelOsmService._geocode_bbox(area_name)
        if bbox is None:
            return []
        return await HotelOsmService._search_nominatim_hotels(bbox, limit)
