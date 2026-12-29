from unittest.mock import patch

import pytest


@pytest.mark.asyncio
async def test_register_creates_unverified_user(client):
    response = await client.post(
        "/api/v1/auth/register", json={"name": "Alice", "email": "alice@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["email"] == "alice@example.com"
    assert body["data"]["is_email_verified"] is False


@pytest.mark.asyncio
async def test_register_rejects_duplicate_email(client):
    payload = {"name": "Alice", "email": "alice@example.com", "password": "password123"}
    await client.post("/api/v1/auth/register", json=payload)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_register_rejects_invalid_email(client):
    response = await client.post(
        "/api/v1/auth/register", json={"name": "Alice", "email": "not-an-email", "password": "password123"}
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_full_otp_verification_flow(client):
    captured = {}
    with patch(
        "app.services.auth_service.EmailService.send_otp_email",
        side_effect=lambda to, otp: captured.update(otp=otp),
    ):
        await client.post(
            "/api/v1/auth/register", json={"name": "Bob", "email": "bob@example.com", "password": "password123"}
        )

    # wrong OTP is rejected
    wrong = await client.post("/api/v1/auth/verify-otp", json={"email": "bob@example.com", "otp": "000000"})
    assert wrong.status_code == 400

    # correct OTP verifies and returns tokens
    correct = await client.post("/api/v1/auth/verify-otp", json={"email": "bob@example.com", "otp": captured["otp"]})
    assert correct.status_code == 200
    assert "access_token" in correct.json()["data"]
    assert "refresh_token" in correct.json()["data"]


@pytest.mark.asyncio
async def test_login_with_wrong_password_is_rejected(client, registered_user):
    response = await client.post("/api/v1/auth/login", json={"email": registered_user["email"], "password": "wrong-password"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_and_me_flow(client, registered_user):
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": registered_user["email"], "password": registered_user["password"]}
    )
    assert login_resp.status_code == 200
    access_token = login_resp.json()["data"]["access_token"]

    me_resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["data"]["email"] == registered_user["email"]


@pytest.mark.asyncio
async def test_me_without_token_is_unauthorized(client):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token_issues_new_access_token(client, registered_user):
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": registered_user["email"], "password": registered_user["password"]}
    )
    refresh_token = login_resp.json()["data"]["refresh_token"]

    refresh_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_resp.status_code == 200
    assert "access_token" in refresh_resp.json()["data"]


@pytest.mark.asyncio
async def test_change_password_requires_correct_current_password(client, auth_headers):
    response = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "wrong", "new_password": "newpassword123"},
        headers=auth_headers,
    )
    assert response.status_code == 400
