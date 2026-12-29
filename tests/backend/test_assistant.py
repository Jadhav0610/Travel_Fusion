from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest


def _fake_gemini_client(reply_text="Mysore Palace is a former royal residence known for its Indo-Saracenic architecture."):
    fake_response = SimpleNamespace(text=reply_text)
    fake_client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(
        generate_content=AsyncMock(return_value=fake_response)
    )))
    return fake_client


def _patch_gemini(reply_text=None):
    """Patches GEMINI_API_KEY (so _call_gemini doesn't short-circuit) and the SDK client,
    matching the real call path: _call_gemini -> _get_gemini_client -> client.aio.models.generate_content."""
    fake_client = _fake_gemini_client(reply_text) if reply_text else _fake_gemini_client()
    return (
        patch("app.services.assistant_service.settings.GEMINI_API_KEY", "fake-gemini-key"),
        patch("app.services.assistant_service.AssistantService._get_gemini_client", return_value=fake_client),
        fake_client,
    )


@pytest.mark.asyncio
async def test_chat_with_no_providers_configured_returns_502(client, auth_headers):
    response = await client.post(
        "/api/v1/assistant/chat", json={"message": "Tell me about Mysore Palace"}, headers=auth_headers
    )
    assert response.status_code == 502


@pytest.mark.asyncio
async def test_chat_creates_session_and_grounds_reply_in_real_index(client, auth_headers):
    key_patch, client_patch, fake_client = _patch_gemini()
    with key_patch, client_patch:
        response = await client.post(
            "/api/v1/assistant/chat",
            json={"message": "What is special about Mysore Palace?"},
            headers=auth_headers,
        )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["session_id"]
    assert data["provider"] == "gemini"
    assert "Mysore Palace" in data["reply"]
    assert len(data["sources"]) > 0
    assert any("mysore" in s["ref"].lower() for s in data["sources"])

    # generate_content was actually called with retrieved context injected into the prompt
    call_kwargs = fake_client.aio.models.generate_content.call_args.kwargs
    contents = call_kwargs["contents"]
    last_message_text = contents[-1].parts[0].text
    assert "CONTEXT:" in last_message_text
    assert "Mysore Palace" in last_message_text


@pytest.mark.asyncio
async def test_chat_follow_up_reuses_session_and_history(client, auth_headers):
    key_patch, client_patch, fake_client = _patch_gemini("It was built between 1897 and 1912.")
    with key_patch, client_patch:
        first = await client.post(
            "/api/v1/assistant/chat", json={"message": "Tell me about Mysore Palace"}, headers=auth_headers
        )
        session_id = first.json()["data"]["session_id"]

        second = await client.post(
            "/api/v1/assistant/chat",
            json={"message": "When was it built?", "session_id": session_id},
            headers=auth_headers,
        )

    assert second.status_code == 200
    assert second.json()["data"]["session_id"] == session_id

    call_kwargs = fake_client.aio.models.generate_content.call_args.kwargs
    contents = call_kwargs["contents"]
    # history (user + assistant from turn 1) plus the new grounded user turn
    assert len(contents) == 3
    assert contents[0].role == "user"
    assert contents[1].role == "model"


@pytest.mark.asyncio
async def test_chat_with_unknown_session_id_returns_404(client, auth_headers):
    key_patch, client_patch, _ = _patch_gemini()
    with key_patch, client_patch:
        response = await client.post(
            "/api/v1/assistant/chat",
            json={"message": "Hello", "session_id": "000000000000000000000000"},
            headers=auth_headers,
        )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_sessions(client, auth_headers):
    key_patch, client_patch, _ = _patch_gemini()
    with key_patch, client_patch:
        await client.post("/api/v1/assistant/chat", json={"message": "Tell me about Mysore Palace"}, headers=auth_headers)

    response = await client.get("/api/v1/assistant/sessions", headers=auth_headers)
    assert response.status_code == 200
    sessions = response.json()["data"]
    assert len(sessions) == 1
    assert sessions[0]["message_count"] == 2


@pytest.mark.asyncio
async def test_chat_falls_back_to_openrouter_when_gemini_fails(client, auth_headers, monkeypatch):
    # Patching httpx.AsyncClient.post at class level would also intercept the test client's own
    # HTTP calls (it's an httpx.AsyncClient too), so mock the provider methods directly instead.
    monkeypatch.setattr("app.services.assistant_service.settings.GEMINI_API_KEY", "fake-gemini-key")
    monkeypatch.setattr("app.services.assistant_service.settings.OPENROUTER_API_KEY", "fake-openrouter-key")

    with patch(
        "app.services.assistant_service.AssistantService._call_gemini",
        AsyncMock(side_effect=RuntimeError("quota exceeded")),
    ), patch(
        "app.services.assistant_service.AssistantService._call_openrouter",
        AsyncMock(return_value="Fallback reply from OpenRouter."),
    ):
        response = await client.post(
            "/api/v1/assistant/chat", json={"message": "Tell me about Mysore Palace"}, headers=auth_headers
        )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["provider"] == "openrouter"
    assert data["reply"] == "Fallback reply from OpenRouter."


@pytest.mark.asyncio
async def test_chat_returns_502_when_every_provider_fails(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.assistant_service.settings.GEMINI_API_KEY", "fake-gemini-key")
    monkeypatch.setattr("app.services.assistant_service.settings.OPENROUTER_API_KEY", "fake-openrouter-key")
    monkeypatch.setattr("app.services.assistant_service.settings.GROQ_API_KEY", "fake-groq-key")

    with patch(
        "app.services.assistant_service.AssistantService._call_gemini",
        AsyncMock(side_effect=RuntimeError("gemini quota exceeded")),
    ), patch(
        "app.services.assistant_service.AssistantService._call_openrouter",
        AsyncMock(side_effect=RuntimeError("openrouter rate limited")),
    ), patch(
        "app.services.assistant_service.AssistantService._call_groq",
        AsyncMock(side_effect=RuntimeError("groq rate limited")),
    ):
        response = await client.post(
            "/api/v1/assistant/chat", json={"message": "Tell me about Mysore Palace"}, headers=auth_headers
        )

    assert response.status_code == 502
