"""
Regression coverage for a real bug found by testing against a live OpenRouteService key:
NavigationService.get_route used to GET the ORS directions endpoint and parse the response as
the classic `{"routes": [...]}` shape — but ORS's GET endpoint always returns GeoJSON
(`{"features": [...]}`), so every real route request 500'd with `KeyError: 'routes'`. The fix
was switching to POST, which does return the classic shape. These tests pin that shape.

Mocking note: patching httpx.AsyncClient.post at the class level would also intercept the test
client's own requests (it's an httpx.AsyncClient too, via ASGITransport), so the mock below only
intercepts calls whose URL matches the external service and passes everything else through to
the real implementation.
"""

from unittest.mock import patch

import httpx
import pytest

_REAL_POST = httpx.AsyncClient.post

# Trimmed but structurally real response captured from a live ORS driving-car request —
# classic format: routes[] with an encoded-polyline `geometry` string, not GeoJSON features[].
ORS_ROUTE_FIXTURE = {
    "routes": [
        {
            "summary": {"distance": 2550.3, "duration": 242.6},
            "geometry": "smsmD{zfvM@e@nBFL@JDFJDL",
            "segments": [
                {
                    "distance": 2550.3,
                    "duration": 242.6,
                    "steps": [
                        {"distance": 111.4, "duration": 20.1, "instruction": "Head east"},
                        {"distance": 0.0, "duration": 0.0, "instruction": "Arrive at your destination"},
                    ],
                }
            ],
        }
    ]
}

OVERPASS_FIXTURE = {
    "elements": [
        {"lat": 28.61, "lon": 77.20, "tags": {"name": "Hotel Example", "addr:street": "MG Road"}},
        {"lat": 28.62, "lon": 77.21, "tags": {}},  # unnamed — should be filtered out
    ]
}


async def _selective_post(self, url, *args, **kwargs):
    url_str = str(url)
    if "openrouteservice.org" in url_str:
        return httpx.Response(200, json=ORS_ROUTE_FIXTURE, request=httpx.Request("POST", url_str))
    if "overpass-api.de" in url_str:
        return httpx.Response(200, json=OVERPASS_FIXTURE, request=httpx.Request("POST", url_str))
    return await _REAL_POST(self, url, *args, **kwargs)


@pytest.mark.asyncio
async def test_get_route_without_ors_key_returns_502(client):
    response = await client.post(
        "/api/v1/navigation/route",
        json={"origin_lat": 28.6139, "origin_lon": 77.209, "destination_lat": 28.6129, "destination_lon": 77.2295},
    )
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_get_route_parses_the_classic_ors_response_shape(client, monkeypatch):
    monkeypatch.setattr(
        "app.services.navigation_service.settings.OPENROUTESERVICE_API_KEY", "fake-ors-key"
    )
    with patch("httpx.AsyncClient.post", _selective_post):
        response = await client.post(
            "/api/v1/navigation/route",
            json={"origin_lat": 28.6139, "origin_lon": 77.209, "destination_lat": 28.6129, "destination_lon": 77.2295},
        )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["distance_km"] == 2.55
    assert data["duration_minutes"] == 4.0
    assert data["polyline"] == "smsmD{zfvM@e@nBFL@JDFJDL"  # an encoded-polyline string, not a GeoJSON dict
    assert len(data["steps"]) == 2
    assert data["steps"][0]["instruction"] == "Head east"


@pytest.mark.asyncio
async def test_find_nearby_filters_unnamed_places(client):
    with patch("httpx.AsyncClient.post", _selective_post):
        response = await client.post(
            "/api/v1/navigation/nearby",
            json={"latitude": 28.6139, "longitude": 77.209, "category": "hotel"},
        )

    assert response.status_code == 200
    places = response.json()["data"]
    assert len(places) == 1
    assert places[0]["name"] == "Hotel Example"
