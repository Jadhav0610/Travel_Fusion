import pytest


@pytest.mark.asyncio
async def test_post_and_list_review(client, auth_headers):
    create_resp = await client.post(
        "/api/v1/reviews",
        json={"target_type": "landmark", "target_id": "abc123", "rating": 4.5, "comment": "Loved it!"},
        headers=auth_headers,
    )
    assert create_resp.status_code == 200

    list_resp = await client.get("/api/v1/reviews/landmark/abc123")
    body = list_resp.json()["data"]
    assert body["total_reviews"] == 1
    assert body["average_rating"] == 4.5


@pytest.mark.asyncio
async def test_review_rating_out_of_range_is_rejected(client, auth_headers):
    response = await client.post(
        "/api/v1/reviews",
        json={"target_type": "landmark", "target_id": "abc123", "rating": 7, "comment": "Too high"},
        headers=auth_headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_like_review_toggles(client, auth_headers):
    create_resp = await client.post(
        "/api/v1/reviews",
        json={"target_type": "landmark", "target_id": "abc123", "rating": 5, "comment": "Great!"},
        headers=auth_headers,
    )
    review_id = create_resp.json()["data"]["id"]

    liked = await client.post(f"/api/v1/reviews/{review_id}/like", headers=auth_headers)
    assert len(liked.json()["data"]["liked_by_user_ids"]) == 1

    unliked = await client.post(f"/api/v1/reviews/{review_id}/like", headers=auth_headers)
    assert len(unliked.json()["data"]["liked_by_user_ids"]) == 0


@pytest.mark.asyncio
async def test_reporting_a_review_twice_is_rejected(client, auth_headers):
    create_resp = await client.post(
        "/api/v1/reviews",
        json={"target_type": "landmark", "target_id": "abc123", "rating": 1, "comment": "Spam"},
        headers=auth_headers,
    )
    review_id = create_resp.json()["data"]["id"]

    first = await client.post(f"/api/v1/reviews/{review_id}/report", headers=auth_headers)
    assert first.status_code == 200

    second = await client.post(f"/api/v1/reviews/{review_id}/report", headers=auth_headers)
    assert second.status_code == 400


@pytest.mark.asyncio
async def test_favorite_toggle(client, auth_headers):
    first = await client.post("/api/v1/favorites/landmark/abc123/toggle", headers=auth_headers)
    assert first.json()["data"]["is_favorited"] is True

    second = await client.post("/api/v1/favorites/landmark/abc123/toggle", headers=auth_headers)
    assert second.json()["data"]["is_favorited"] is False


@pytest.mark.asyncio
async def test_list_favorites(client, auth_headers):
    await client.post("/api/v1/favorites/landmark/abc123/toggle", headers=auth_headers)
    await client.post("/api/v1/favorites/hotel/hotel456/toggle", headers=auth_headers)

    response = await client.get("/api/v1/favorites", headers=auth_headers)
    assert len(response.json()["data"]) == 2
