"""
Covers the OpenStreetMap real-hotel fallback: when no admin-curated hotel exists for a
searched city, HotelService.recommend() pulls real names/locations from Overpass and an
estimated nightly price from the same cost reference the Budget Planner uses — never a
fabricated live price.

Mocking note: patching httpx.AsyncClient.get/post at the class level would also intercept the
test client's own requests (it's an httpx.AsyncClient too, via ASGITransport), so these mocks
only intercept calls to the external OSM hosts and pass everything else through.
"""

from unittest.mock import patch

import httpx
import pytest

from app.models.hotel import Hotel
from app.models.landmark import GeoPoint

_REAL_GET = httpx.AsyncClient.get
_REAL_POST = httpx.AsyncClient.post

NOMINATIM_FIXTURE = [{"address": {"state": "Rajasthan"}}]
OVERPASS_FIXTURE = {
    "elements": [
        {"type": "node", "lat": 26.91, "lon": 75.78, "tags": {"tourism": "hotel", "name": "Hotel Pink City", "stars": "4"}},
        {"type": "way", "center": {"lat": 26.92, "lon": 75.79}, "tags": {"tourism": "hotel", "name": "Jaipur Heritage Inn"}},
        {"type": "node", "lat": 26.93, "lon": 75.80, "tags": {"tourism": "hotel"}},  # no name — should be skipped
    ]
}


async def _selective_get(self, url, *args, **kwargs):
    if "nominatim.openstreetmap.org" in str(url):
        return httpx.Response(200, json=NOMINATIM_FIXTURE, request=httpx.Request("GET", str(url)))
    return await _REAL_GET(self, url, *args, **kwargs)


async def _selective_post(self, url, *args, **kwargs):
    if "overpass-api.de" in str(url):
        return httpx.Response(200, json=OVERPASS_FIXTURE, request=httpx.Request("POST", str(url)))
    return await _REAL_POST(self, url, *args, **kwargs)


@pytest.mark.asyncio
async def test_recommend_falls_back_to_real_osm_hotels_when_no_curated_inventory(client):
    with patch("httpx.AsyncClient.get", _selective_get), patch("httpx.AsyncClient.post", _selective_post):
        response = await client.get("/api/v1/hotels/recommendations", params={"city": "Jaipur"})

    assert response.status_code == 200
    hotels = response.json()["data"]
    assert len(hotels) == 2  # the unnamed element is filtered out
    names = {h["name"] for h in hotels}
    assert names == {"Hotel Pink City", "Jaipur Heritage Inn"}

    for h in hotels:
        assert h["state"] == "Rajasthan"
        assert h["source"] == "openstreetmap"
        assert h["price_is_estimated"] is True
        assert h["price_per_night_inr"] > 0

    pink_city = next(h for h in hotels if h["name"] == "Hotel Pink City")
    assert pink_city["rating"] == 4.0
    heritage_inn = next(h for h in hotels if h["name"] == "Jaipur Heritage Inn")
    assert heritage_inn["rating"] == 0.0  # no stars tag — honestly left unrated, not guessed


@pytest.mark.asyncio
async def test_recommend_prefers_curated_hotels_over_osm_fallback(client):
    curated = Hotel(
        name="The Curated Palace", city="Jaipur", state="Rajasthan",
        location=GeoPoint(latitude=26.9, longitude=75.8),
        price_per_night_inr=8000, rating=4.5, hotel_type=["luxury"],
    )
    await curated.insert()

    with patch("httpx.AsyncClient.get", _selective_get), patch("httpx.AsyncClient.post", _selective_post):
        response = await client.get("/api/v1/hotels/recommendations", params={"city": "Jaipur"})

    hotels = response.json()["data"]
    assert len(hotels) == 1
    assert hotels[0]["name"] == "The Curated Palace"
    assert hotels[0]["source"] == "curated"


@pytest.mark.asyncio
async def test_recommend_second_search_reuses_cached_osm_hotels(client):
    with patch("httpx.AsyncClient.get", _selective_get), patch("httpx.AsyncClient.post", _selective_post):
        first = await client.get("/api/v1/hotels/recommendations", params={"city": "Jaipur"})
        second = await client.get("/api/v1/hotels/recommendations", params={"city": "Jaipur"})

    assert {h["id"] for h in first.json()["data"]} == {h["id"] for h in second.json()["data"]}
    # cached, not re-inserted — same two hotel documents in the DB, not four
    assert await Hotel.find(Hotel.city == "Jaipur").count() == 2
