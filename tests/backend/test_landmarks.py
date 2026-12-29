import pytest

from app.models.landmark import GeoPoint, Landmark


async def _seed_landmark(class_label="tajmahal", name="Taj Mahal", state="Uttar Pradesh", popularity=100.0):
    landmark = Landmark(
        class_label=class_label,
        name=name,
        state=state,
        city="Agra",
        location=GeoPoint(latitude=27.17, longitude=78.04),
        description="A white marble mausoleum.",
        history="Built by Shah Jahan.",
        unesco_status=True,
        popularity_score=popularity,
    )
    await landmark.insert()
    return landmark


@pytest.mark.asyncio
async def test_list_landmarks_empty(client):
    response = await client.get("/api/v1/landmarks")
    assert response.status_code == 200
    assert response.json()["data"] == []
    assert response.json()["total"] == 0


@pytest.mark.asyncio
async def test_list_landmarks_sorted_by_popularity(client):
    await _seed_landmark("tajmahal", "Taj Mahal", popularity=100.0)
    await _seed_landmark("qutub_minar", "Qutub Minar", popularity=50.0)

    response = await client.get("/api/v1/landmarks")
    names = [item["name"] for item in response.json()["data"]]
    assert names == ["Taj Mahal", "Qutub Minar"]


@pytest.mark.asyncio
async def test_get_landmark_by_class_label(client):
    await _seed_landmark("tajmahal", "Taj Mahal")

    response = await client.get("/api/v1/landmarks/by-class/tajmahal")
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Taj Mahal"


@pytest.mark.asyncio
async def test_get_landmark_by_unknown_class_label_returns_404(client):
    response = await client.get("/api/v1/landmarks/by-class/nonexistent_monument")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_search_landmarks_by_name(client):
    await _seed_landmark("tajmahal", "Taj Mahal")
    await _seed_landmark("qutub_minar", "Qutub Minar")

    response = await client.get("/api/v1/landmarks/search", params={"q": "Taj"})
    assert response.status_code == 200
    results = response.json()["data"]
    assert len(results) == 1
    assert results[0]["name"] == "Taj Mahal"


@pytest.mark.asyncio
async def test_prediction_lookup_increments_popularity(client):
    landmark = await _seed_landmark("tajmahal", "Taj Mahal", popularity=10.0)

    await client.get("/api/v1/landmarks/by-class/tajmahal")

    refreshed = await landmark.__class__.get(landmark.id)
    assert refreshed.popularity_score == 11.0
