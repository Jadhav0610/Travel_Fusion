import pytest


@pytest.mark.asyncio
async def test_plan_structured_trip_generates_day_plans(client, auth_headers):
    response = await client.post(
        "/api/v1/trips/plan",
        json={
            "destination": "Goa",
            "duration_days": 3,
            "budget_inr": 15000,
            "group_size": 2,
            "travel_type": "couple",
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    trip = response.json()["data"]
    assert trip["destination"] == "Goa"
    assert len(trip["day_plans"]) == 3
    assert trip["status"] == "planned"
    assert trip["generated_by_ai"] is True


@pytest.mark.asyncio
async def test_plan_requires_authentication(client):
    response = await client.post(
        "/api/v1/trips/plan", json={"destination": "Goa", "duration_days": 2, "budget_inr": 10000}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_plan_from_natural_language_prompt(client, auth_headers):
    response = await client.post(
        "/api/v1/trips/plan/from-prompt",
        json={"prompt": "I want a romantic 3-day Goa trip under Rs 15,000."},
        headers=auth_headers,
    )
    assert response.status_code == 200
    trip = response.json()["data"]
    assert trip["destination"] == "Goa"
    assert trip["duration_days"] == 3
    assert trip["travel_type"] == "couple"
    assert trip["group_size"] == 2


@pytest.mark.asyncio
async def test_itinerary_does_not_repeat_the_same_named_activity_across_days(client, auth_headers):
    """Regression test: the planner used to reuse the same landmark every day when the
    destination's activity pool was small, e.g. showing 'Visit: X' on both Day 1 and Day 2."""
    response = await client.post(
        "/api/v1/trips/plan",
        json={"destination": "SomeUnseededPlace", "duration_days": 3, "budget_inr": 12000},
        headers=auth_headers,
    )
    day_plans = response.json()["data"]["day_plans"]
    morning_activities = [day["morning_activities"][0] for day in day_plans]
    assert len(set(morning_activities)) == len(morning_activities)


@pytest.mark.asyncio
async def test_get_trip_owned_by_another_user_is_forbidden(client, auth_headers):
    plan_resp = await client.post(
        "/api/v1/trips/plan", json={"destination": "Goa", "duration_days": 2, "budget_inr": 10000}, headers=auth_headers
    )
    trip_id = plan_resp.json()["data"]["id"]

    # a second, different user should not be able to read the first user's trip
    from unittest.mock import patch

    captured = {}
    with patch("app.services.auth_service.EmailService.send_otp_email", side_effect=lambda to, otp: captured.update(otp=otp)):
        await client.post("/api/v1/auth/register", json={"name": "Eve", "email": "eve@example.com", "password": "password123"})
    verify_resp = await client.post("/api/v1/auth/verify-otp", json={"email": "eve@example.com", "otp": captured["otp"]})
    eve_token = verify_resp.json()["data"]["access_token"]

    response = await client.get(f"/api/v1/trips/{trip_id}", headers={"Authorization": f"Bearer {eve_token}"})
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_export_trip_pdf(client, auth_headers):
    plan_resp = await client.post(
        "/api/v1/trips/plan", json={"destination": "Goa", "duration_days": 2, "budget_inr": 10000}, headers=auth_headers
    )
    trip_id = plan_resp.json()["data"]["id"]

    response = await client.get(f"/api/v1/trips/{trip_id}/export", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"
