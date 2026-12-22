"""Pydantic schemas for interview sessions."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.entities import InterviewMode, SessionStatus


class SessionCreateRequest(BaseModel):
    """Create a candidate session (FR-01, FR-02, FR-03)."""

    candidate_name: str = Field(..., min_length=1, max_length=120)
    target_role: str = Field(..., min_length=2, max_length=160)
    role_description: str | None = Field(default=None, max_length=1200)

    @field_validator("candidate_name", "target_role")
    @classmethod
    def strip_and_reject_empty(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Field cannot be empty or whitespace only.")
        return trimmed

    @field_validator("role_description")
    @classmethod
    def strip_optional_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed or None


class SessionResponse(BaseModel):
    """Public session representation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    candidate_name: str
    target_role: str
    role_description: str | None = None
    mode: InterviewMode
    status: SessionStatus
    difficulty: str
    current_question_index: int
    max_followups: int
    followups_used: int
    video_consent_given: bool
    video_session_id: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    expires_at: datetime | None = None


class SessionCreateResponse(SessionResponse):
    """Returned once on creation, including the secret session_token."""

    session_token: str


class SessionDeleteResponse(BaseModel):
    """Confirmation of session deletion (Section 13 #15)."""

    deleted: bool
    session_id: str
    message: str
