"""Unit tests for GroqService JSON extraction, retries, and error handling."""

import json

import httpx
import pytest

from app.core.config import Settings
from app.core.exceptions import AppError
from app.services.groq_service import GroqService, _extract_json_object


def test_extract_json_object_handles_fences_and_prefix() -> None:
    assert _extract_json_object('{"a": 1}') == {"a": 1}
    assert _extract_json_object("Here you go:\n```json\n{\"b\": 2}\n```") == {"b": 2}
    assert _extract_json_object('Result: {"c": 3} done') == {"c": 3}


@pytest.mark.anyio
async def test_groq_service_fails_when_unconfigured() -> None:
    settings = Settings(GROQ_API_KEY="", GROQ_MODEL="")
    svc = GroqService(settings)
    with pytest.raises(AppError) as exc:
        await svc.extract_resume_profile(session_id="s1", target_role="Dev", resume_text="Python dev")
    assert exc.value.code == "LLM_NOT_CONFIGURED"


@pytest.mark.anyio
async def test_groq_service_retries_on_rate_limit_then_succeeds(monkeypatch) -> None:
    settings = Settings(
        GROQ_API_KEY="fake-key",
        GROQ_MODEL="fake-model",
        GROQ_MAX_RETRIES=2,
        GROQ_TIMEOUT_SECONDS=5,
    )
    svc = GroqService(settings)

    calls = {"count": 0}

    async def fake_post(self, url, headers=None, json=None):
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(429, json={"error": {"message": "rate limited"}})
        payload = {
            "choices": [
                {
                    "message": {
                        "content": '{"summary": "Python dev", "skills": ["Python"]}'
                    }
                }
            ]
        }
        return httpx.Response(200, json=payload)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    result = await svc.extract_resume_profile(
        session_id="s1",
        target_role="Python Developer",
        resume_text="Experienced Python developer.",
    )
    assert calls["count"] == 2
    assert result.skills == ["Python"]


@pytest.mark.anyio
async def test_groq_service_rejects_invalid_scores_after_retries(monkeypatch) -> None:
    settings = Settings(
        GROQ_API_KEY="fake-key",
        GROQ_MODEL="fake-model",
        GROQ_MAX_RETRIES=1,
        GROQ_TIMEOUT_SECONDS=5,
    )
    svc = GroqService(settings)

    async def fake_post(self, url, headers=None, json=None):
        bad_eval = {
            "scores": {
                "relevance": 99,  # invalid > 5
                "role_knowledge": 3,
                "reasoning": 3,
                "clarity": 3,
                "evidence": 3,
            },
            "strengths": [],
            "improvements": [],
            "feedback": "Invalid rating test.",
        }
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json_dumps(bad_eval)}}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    with pytest.raises(AppError) as exc:
        await svc.evaluate_answer(
            session_id="s1",
            target_role="Python Dev",
            category="role_knowledge",
            question_text="Explain GIL",
            evaluation_criteria=[],
            answer_text="The GIL allows one thread to execute Python bytecode.",
        )
    assert exc.value.code == "LLM_INVALID_OUTPUT"


def json_dumps(data) -> str:
    return json.dumps(data)
