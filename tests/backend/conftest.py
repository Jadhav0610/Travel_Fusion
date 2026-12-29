import pytest
import pytest_asyncio
from beanie import init_beanie
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app.database.connection import DOCUMENT_MODELS
from app.main import app
from app.middleware.rate_limiter import limiter


@pytest_asyncio.fixture(autouse=True)
async def fresh_database():
    """Every test gets its own isolated in-memory Mongo instance — no cross-test state leakage,
    and no real MongoDB required to run the suite."""
    mongo_client = AsyncMongoMockClient(tz_aware=True)
    database = mongo_client["travel_fusion_test"]
    await init_beanie(database=database, document_models=DOCUMENT_MODELS)
    yield database


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """slowapi's counters are process-global and persist across tests (all of which share the
    same fake client 'IP' under ASGITransport), so without this the auth rate limits added for
    real abuse protection start rejecting legitimate test requests after a handful of tests."""
    limiter.reset()
    yield


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def registered_user(client):
    """Registers + OTP-verifies a user, returning (email, password, access_token)."""
    from unittest.mock import patch

    email = "testuser@example.com"
    password = "password123"

    captured_otp = {}
    with patch("app.services.auth_service.EmailService.send_otp_email", side_effect=lambda to, otp: captured_otp.update(otp=otp)):
        await client.post("/api/v1/auth/register", json={"name": "Test User", "email": email, "password": password})

    verify_resp = await client.post("/api/v1/auth/verify-otp", json={"email": email, "otp": captured_otp["otp"]})
    access_token = verify_resp.json()["data"]["access_token"]

    return {"email": email, "password": password, "access_token": access_token}


@pytest.fixture
def auth_headers(registered_user):
    return {"Authorization": f"Bearer {registered_user['access_token']}"}
