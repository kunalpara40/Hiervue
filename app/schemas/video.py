"""Pydantic schemas for Beyond Presence video avatar integration."""

from pydantic import BaseModel, Field


class VideoSessionRequest(BaseModel):
    """Request to launch an AI avatar session."""

    consent_confirmed: bool = Field(
        default=False,
        description="User explicitly consents to audio/video processing (Section 13 #12).",
    )
    avatar_config: dict[str, str] | None = None


class VideoStatusResponse(BaseModel):
    """Adapter capability and configuration status."""

    provider: str = "Beyond Presence"
    configured: bool
    available: bool
    ai_generated_label: str = "AI-generated interviewer avatar"
    message: str
    fallback_mode: str = "text"


class VideoSessionResponse(BaseModel):
    """Created video avatar session details."""

    session_id: str
    video_session_id: str
    provider: str = "Beyond Presence"
    status: str
    ai_generated_label: str = "AI-generated interviewer avatar"
    current_question_text: str | None = None
    stream_url: str | None = None
    join_token: str | None = None
    fallback_available: bool = True
    message: str = ""
