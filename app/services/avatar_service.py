"""Beyond Presence video avatar adapter (PRD Section 5.5 & Section 16.1).

Uses Beyond Presence's verified REST API (https://docs.bey.dev):
- Auth header: `x-api-key: <BEYOND_PRESENCE_API_KEY>`
- List avatars: `GET {base_url}/v1/avatars`
- Create session agent: `POST {base_url}/v1/agents`
- Live browser embed URL: `https://bey.chat/{agent_id}`
- Cleanup session agent: `DELETE {base_url}/v1/agents/{agent_id}`
"""

import logging
from abc import ABC, abstractmethod
from typing import Any

import httpx
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)

BEY_CHAT_EMBED_BASE = "https://bey.chat"


class AvatarProvider(ABC):
    """Replaceable interface for AI video avatar providers."""

    @abstractmethod
    def get_status(self) -> dict[str, Any]:
        """Return whether the provider is configured and ready."""

    @abstractmethod
    async def list_avatars(self) -> list[dict[str, Any]]:
        """List available avatars from the provider."""

    @abstractmethod
    async def create_session(
        self,
        *,
        session_id: str,
        candidate_name: str,
        target_role: str,
        opening_question: str,
        planned_questions: list[str] | None = None,
        avatar_config: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Create a disposable avatar interview agent via the provider API."""

    @abstractmethod
    async def delete_session(self, video_session_id: str) -> None:
        """Best-effort cleanup of a temporary avatar session/agent."""


def _build_interviewer_prompt(
    *,
    candidate_name: str,
    target_role: str,
    planned_questions: list[str],
) -> str:
    questions_block = "\n".join(
        f"{idx}. {q}" for idx, q in enumerate(planned_questions, start=1)
    )
    return (
        f"You are InterviewAI, a supportive and professional mock interviewer conducting a "
        f"practice interview with {candidate_name} for the {target_role} role.\n"
        "Ask ONE question at a time, listen carefully, and ask at most one short follow-up "
        "when an answer needs clarification or a concrete example.\n"
        "Never evaluate appearance, emotion, personality, accent, or protected traits. "
        "Never claim to make hiring decisions — this is a practice session.\n"
        "Planned interview questions:\n"
        f"{questions_block}\n"
        "After the final question, thank the candidate and remind them to end the session "
        "to view their rubric-based practice report."
    )


class BeyondPresenceAdapter(AvatarProvider):
    """Adapter for Beyond Presence's Managed Agent API (`api.bey.dev/v1`)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self.settings.beyond_presence_api_key.strip(),
            "Content-Type": "application/json",
        }

    def get_status(self) -> dict[str, Any]:
        configured = self.settings.beyond_presence_configured
        if not configured:
            return {
                "provider": "Beyond Presence",
                "configured": False,
                "available": False,
                "ai_generated_label": "AI-generated interviewer avatar",
                "message": (
                    "Video avatar mode requires BEYOND_PRESENCE_API_KEY and "
                    "BEYOND_PRESENCE_BASE_URL (https://api.bey.dev). You can continue "
                    "in Text Interview mode without losing progress."
                ),
                "fallback_mode": "text",
            }
        return {
            "provider": "Beyond Presence",
            "configured": True,
            "available": True,
            "ai_generated_label": "AI-generated interviewer avatar",
            "message": "Beyond Presence avatar video mode is ready.",
            "fallback_mode": "text",
        }

    async def list_avatars(self) -> list[dict[str, Any]]:
        if not self.settings.beyond_presence_configured:
            return []
        base_url = self.settings.beyond_presence_base_url.rstrip("/")
        url = f"{base_url}/v1/avatars"
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.beyond_presence_timeout_seconds
            ) as client:
                response = await client.get(url, headers=self._headers())
            if response.status_code >= 400:
                logger.warning("Beyond Presence list_avatars error status=%d", response.status_code)
                return []
            payload = response.json()
            items = payload.get("data", []) if isinstance(payload, dict) else []
            return [item for item in items if isinstance(item, dict)]
        except (httpx.RequestError, ValueError) as exc:
            logger.warning("Beyond Presence list_avatars failed err=%s", type(exc).__name__)
            return []

    async def _resolve_avatar_id(self, avatar_config: dict[str, str] | None) -> str:
        if avatar_config and avatar_config.get("avatar_id", "").strip():
            return avatar_config["avatar_id"].strip()
        if self.settings.beyond_presence_avatar_id.strip():
            return self.settings.beyond_presence_avatar_id.strip()

        avatars = await self.list_avatars()
        for item in avatars:
            if item.get("status") == "available" and item.get("id"):
                return str(item["id"])
        for item in avatars:
            if item.get("id"):
                return str(item["id"])

        raise AppError(
            code="AVATAR_NOT_AVAILABLE",
            message=(
                "No available Beyond Presence avatar was found for this account. "
                "Your session is saved — please switch to Text Interview mode."
            ),
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"fallback_mode": "text"},
        )

    async def create_session(
        self,
        *,
        session_id: str,
        candidate_name: str,
        target_role: str,
        opening_question: str,
        planned_questions: list[str] | None = None,
        avatar_config: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        if not self.settings.beyond_presence_configured:
            raise AppError(
                code="AVATAR_PROVIDER_NOT_CONFIGURED",
                message=(
                    "Beyond Presence video mode is not configured yet. Your session has been "
                    "preserved — please switch to Text Interview mode to continue."
                ),
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                details={"fallback_mode": "text"},
            )

        avatar_id = await self._resolve_avatar_id(avatar_config)
        questions_list = planned_questions or [opening_question]
        system_prompt = _build_interviewer_prompt(
            candidate_name=candidate_name,
            target_role=target_role,
            planned_questions=questions_list,
        )
        greeting = (
            f"Hi {candidate_name}, welcome to your {target_role} practice interview. "
            f"{opening_question}"
        )

        base_url = self.settings.beyond_presence_base_url.rstrip("/")
        url = f"{base_url}/v1/agents"
        payload: dict[str, Any] = {
            "name": f"InterviewAI-{session_id[:8]}",
            "avatar_id": avatar_id,
            "system_prompt": system_prompt,
            "language": "en",
            "greeting": greeting,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.settings.beyond_presence_timeout_seconds
            ) as client:
                response = await client.post(url, headers=self._headers(), json=payload)

            if response.status_code >= 400:
                logger.warning(
                    "Beyond Presence create_agent error status=%d session_id=%s",
                    response.status_code,
                    session_id,
                )
                raise AppError(
                    code="AVATAR_PROVIDER_UNAVAILABLE",
                    message=(
                        f"Beyond Presence could not start the avatar (HTTP {response.status_code}). "
                        "Your session is saved — you can switch back to Text Interview mode."
                    ),
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    details={"fallback_mode": "text"},
                )

            data = response.json()
            agent_id = data.get("id") or data.get("agent_id")
            if not agent_id:
                raise AppError(
                    code="AVATAR_INVALID_RESPONSE",
                    message=(
                        "Beyond Presence returned an unexpected response without an agent ID. "
                        "Your session is saved — please switch to Text Interview mode."
                    ),
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    details={"fallback_mode": "text"},
                )

            agent_id_str = str(agent_id)
            embed_url = f"{BEY_CHAT_EMBED_BASE}/{agent_id_str}"
            logger.info(
                "Beyond Presence agent created session_id=%s agent_id=%s",
                session_id,
                agent_id_str,
            )
            return {
                "video_session_id": agent_id_str,
                "status": "ready",
                "stream_url": embed_url,
                "join_token": None,
            }
        except AppError:
            raise
        except httpx.RequestError as exc:
            logger.warning(
                "Beyond Presence request error session_id=%s err=%s",
                session_id,
                type(exc).__name__,
            )
            raise AppError(
                code="AVATAR_PROVIDER_UNAVAILABLE",
                message=(
                    "Could not connect to the Beyond Presence video service. Your session is saved — "
                    "please switch to Text Interview mode to continue."
                ),
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"fallback_mode": "text"},
            ) from exc

    async def delete_session(self, video_session_id: str) -> None:
        if not video_session_id or not self.settings.beyond_presence_configured:
            return
        base_url = self.settings.beyond_presence_base_url.rstrip("/")
        url = f"{base_url}/v1/agents/{video_session_id}"
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.beyond_presence_timeout_seconds
            ) as client:
                response = await client.delete(url, headers=self._headers())
            logger.info(
                "Beyond Presence agent cleanup agent_id=%s status=%d",
                video_session_id,
                response.status_code,
            )
        except httpx.RequestError as exc:
            logger.warning(
                "Beyond Presence cleanup failed agent_id=%s err=%s",
                video_session_id,
                type(exc).__name__,
            )
