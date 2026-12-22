"""Unit tests for Beyond Presence adapter (api.bey.dev/v1) and fallback."""

import httpx
import pytest

from app.core.config import Settings
from app.core.exceptions import AppError
from app.services.avatar_service import BeyondPresenceAdapter


def test_avatar_status_when_unconfigured() -> None:
    settings = Settings(BEYOND_PRESENCE_API_KEY="", BEYOND_PRESENCE_BASE_URL="")
    adapter = BeyondPresenceAdapter(settings)
    status = adapter.get_status()
    assert status["configured"] is False
    assert status["available"] is False
    assert status["fallback_mode"] == "text"


@pytest.mark.anyio
async def test_avatar_create_raises_clear_fallback_when_unconfigured() -> None:
    settings = Settings(BEYOND_PRESENCE_API_KEY="", BEYOND_PRESENCE_BASE_URL="")
    adapter = BeyondPresenceAdapter(settings)
    with pytest.raises(AppError) as exc:
        await adapter.create_session(
            session_id="s1",
            candidate_name="Alice",
            target_role="Backend Dev",
            opening_question="Tell me about yourself.",
        )
    assert exc.value.code == "AVATAR_PROVIDER_NOT_CONFIGURED"
    assert exc.value.details == {"fallback_mode": "text"}


@pytest.mark.anyio
async def test_avatar_create_uses_x_api_key_and_bey_chat_embed(monkeypatch) -> None:
    settings = Settings(
        BEYOND_PRESENCE_API_KEY="bp_test_key",
        BEYOND_PRESENCE_BASE_URL="https://api.bey.dev",
    )
    adapter = BeyondPresenceAdapter(settings)

    async def fake_get(self, url, headers=None):
        assert url == "https://api.bey.dev/v1/avatars"
        assert headers["x-api-key"] == "bp_test_key"
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "avatar-123", "name": "Sophie", "status": "available", "visibility": "public"}
                ]
            },
        )

    async def fake_post(self, url, headers=None, json=None):
        assert url == "https://api.bey.dev/v1/agents"
        assert headers["x-api-key"] == "bp_test_key"
        assert json["avatar_id"] == "avatar-123"
        assert "Tell me about yourself." in json["system_prompt"]
        assert "Tell me about yourself." in json["greeting"]
        return httpx.Response(200, json={"id": "agent-xyz-789"})

    deleted = {}

    async def fake_delete(self, url, headers=None):
        deleted["url"] = url
        deleted["key"] = headers["x-api-key"]
        return httpx.Response(204)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    monkeypatch.setattr(httpx.AsyncClient, "delete", fake_delete)

    result = await adapter.create_session(
        session_id="s1-abcdef",
        candidate_name="Alice",
        target_role="Backend Dev",
        opening_question="Tell me about yourself.",
        planned_questions=["Tell me about yourself.", "Explain REST APIs."],
    )
    assert result["video_session_id"] == "agent-xyz-789"
    assert result["stream_url"] == "https://bey.chat/agent-xyz-789"

    await adapter.delete_session("agent-xyz-789")
    assert deleted["url"] == "https://api.bey.dev/v1/agents/agent-xyz-789"
    assert deleted["key"] == "bp_test_key"
