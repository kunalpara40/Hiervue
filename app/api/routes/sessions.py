"""Session creation, retrieval, and deletion routes."""

import logging

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    enforce_rate_limit,
    get_authorized_session,
    get_avatar_provider,
    get_repo,
)
from app.services.avatar_service import AvatarProvider
from app.core.config import Settings, get_settings
from app.core.security import generate_session_token, hash_session_token
from app.models.entities import InterviewSession
from app.repositories.interview_repository import InterviewRepository
from app.schemas.session import (
    SessionCreateRequest,
    SessionCreateResponse,
    SessionDeleteResponse,
    SessionResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.post(
    "",
    response_model=SessionCreateResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
def create_session(
    payload: SessionCreateRequest,
    repo: InterviewRepository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
) -> SessionCreateResponse:
    """Create a unique interview session and return its one-time session token."""
    raw_token = generate_session_token()
    token_hash = hash_session_token(raw_token, settings.secret_key)

    session = repo.create_session(
        candidate_name=payload.candidate_name,
        target_role=payload.target_role,
        role_description=payload.role_description,
        session_token_hash=token_hash,
        retention_days=settings.session_retention_days,
        default_max_followups=settings.max_followups_per_session,
    )
    logger.info("Session created session_id=%s", session.id)
    base = SessionResponse.model_validate(session)
    return SessionCreateResponse(**base.model_dump(), session_token=raw_token)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(
    session: InterviewSession = Depends(get_authorized_session),
) -> SessionResponse:
    """Retrieve session metadata and status (supports refresh recovery)."""
    return SessionResponse.model_validate(session)


@router.delete("/{session_id}", response_model=SessionDeleteResponse)
async def delete_session(
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
    avatar_provider: AvatarProvider = Depends(get_avatar_provider),
) -> SessionDeleteResponse:
    """Delete a candidate session and all associated data (Section 13 #15)."""
    session_id = session.id
    video_session_id = session.video_session_id
    if video_session_id:
        await avatar_provider.delete_session(video_session_id)
    repo.delete_session(session)
    logger.info("Session deleted session_id=%s", session_id)
    return SessionDeleteResponse(
        deleted=True,
        session_id=session_id,
        message="Your interview session and associated data have been deleted.",
    )
