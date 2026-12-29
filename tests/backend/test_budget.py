import pytest


@pytest.mark.asyncio
async def test_budget_estimate_categories_sum_to_total(client, auth_headers):
    response = await client.post(
        "/api/v1/budgets/estimate",
        json={"destination": "Goa", "days": 3, "travelers": 2, "total_budget_inr": 50000},
        headers=auth_headers,
    )
    assert response.status_code == 200
    budget = response.json()["data"]
    category_sum = (
        budget["hotel_cost_inr"]
        + budget["food_cost_inr"]
        + budget["transport_cost_inr"]
        + budget["entry_tickets_cost_inr"]
        + budget["shopping_cost_inr"]
        + budget["miscellaneous_cost_inr"]
    )
    assert category_sum == pytest.approx(budget["estimated_total_cost_inr"], abs=0.01)


@pytest.mark.asyncio
async def test_over_budget_estimate_creates_a_notification(client, auth_headers):
    await client.post(
        "/api/v1/budgets/estimate",
        json={"destination": "Goa", "days": 3, "travelers": 2, "total_budget_inr": 5000, "tier": "luxury"},
        headers=auth_headers,
    )

    response = await client.get("/api/v1/notifications", headers=auth_headers)
    notifications = response.json()["data"]["notifications"]
    assert any(n["type"] == "budget_alert" for n in notifications)


@pytest.mark.asyncio
async def test_unknown_city_falls_back_to_default_pricing(client, auth_headers):
    response = await client.post(
        "/api/v1/budgets/estimate",
        json={"destination": "Nowhereville", "days": 1, "travelers": 1, "total_budget_inr": 10000},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["data"]["estimated_total_cost_inr"] > 0


@pytest.mark.asyncio
async def test_export_budget_pdf(client, auth_headers):
    estimate_resp = await client.post(
        "/api/v1/budgets/estimate",
        json={"destination": "Goa", "days": 2, "travelers": 1, "total_budget_inr": 20000},
        headers=auth_headers,
    )
    budget_id = estimate_resp.json()["data"]["id"]

    response = await client.get(f"/api/v1/budgets/{budget_id}/export", headers=auth_headers)
    assert response.status_code == 200
    assert response.content[:4] == b"%PDF"


@pytest.mark.asyncio
async def test_budget_estimate_requires_authentication(client):
    response = await client.post(
        "/api/v1/budgets/estimate", json={"destination": "Goa", "days": 2, "travelers": 1, "total_budget_inr": 20000}
    )
    assert response.status_code == 401
