from pathlib import Path

import pytest

from app.models.landmark import GeoPoint, Landmark

REPO_ROOT = Path(__file__).resolve().parents[2]
TAJ_MAHAL_TEST_IMAGE = next(
    (REPO_ROOT / "datasets" / "landmarks" / "india_landmarks_v4" / "test" / "tajmahal").glob("*.jpg")
)


async def _seed_taj_mahal():
    landmark = Landmark(
        class_label="tajmahal",
        name="Taj Mahal",
        state="Uttar Pradesh",
        city="Agra",
        location=GeoPoint(latitude=27.17, longitude=78.04),
        description="A white marble mausoleum.",
        history="Built by Shah Jahan in memory of Mumtaz Mahal.",
        unesco_status=True,
        popularity_score=50.0,
    )
    await landmark.insert()
    return landmark


@pytest.mark.asyncio
async def test_recognize_landmark_with_real_trained_model(client, auth_headers):
    await _seed_taj_mahal()

    with open(TAJ_MAHAL_TEST_IMAGE, "rb") as f:
        image_bytes = f.read()

    response = await client.post(
        "/api/v1/predictions/recognize",
        files={"file": ("taj.jpg", image_bytes, "image/jpeg")},
        headers=auth_headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["confident"] is True
    assert data["landmark"]["name"] == "Taj Mahal"
    assert data["prediction"]["predicted_class_label"] == "tajmahal"
    assert data["prediction"]["confidence"] > 0.9


@pytest.mark.asyncio
async def test_recognize_rejects_non_image_file(client, auth_headers):
    response = await client.post(
        "/api/v1/predictions/recognize",
        files={"file": ("not_an_image.txt", b"hello world", "text/plain")},
        headers=auth_headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_recognize_requires_auth(client):
    with open(TAJ_MAHAL_TEST_IMAGE, "rb") as f:
        image_bytes = f.read()
    response = await client.post(
        "/api/v1/predictions/recognize", files={"file": ("taj.jpg", image_bytes, "image/jpeg")}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_prediction_history(client, auth_headers):
    await _seed_taj_mahal()
    with open(TAJ_MAHAL_TEST_IMAGE, "rb") as f:
        image_bytes = f.read()
    await client.post(
        "/api/v1/predictions/recognize",
        files={"file": ("taj.jpg", image_bytes, "image/jpeg")},
        headers=auth_headers,
    )

    response = await client.get("/api/v1/predictions/history", headers=auth_headers)
    assert response.status_code == 200
    items = response.json()["data"]
    assert len(items) == 1
    assert items[0]["predicted_class_label"] == "tajmahal"
