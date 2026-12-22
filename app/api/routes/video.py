"""Beyond Presence video avatar session routes (FR-21..FR-25)."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    enforce_rate_limit,
    get_authorized_session,
    get_avatar_provider,
    get_interview_service,
    get_repo,
)
from app.core.exceptions import AppError
from app.models.entities import InterviewMode, InterviewSession, SessionStatus
from app.repositories.interview_repository import InterviewRepository
from app.schemas.video import VideoSessionRequest, VideoSessionResponse, VideoStatusResponse
from app.services.avatar_service import AvatarProvider
from app.services.interview_service import InterviewService

router = APIRouter(prefix="/sessions", tags=["Video Avatar"])


@router.get("/{session_id}/video-session/status", response_model=VideoStatusResponse)
def get_video_status(
    _session: InterviewSession = Depends(get_authorized_session),
    avatar_provider: AvatarProvider = Depends(get_avatar_provider),
) -> VideoStatusResponse:
    """Check whether the Beyond Presence video adapter is configured and available."""
    return VideoStatusResponse.model_validate(avatar_provider.get_status())


@router.get("/{session_id}/video-session/avatars")
async def list_video_avatars(
    _session: InterviewSession = Depends(get_authorized_session),
    avatar_provider: AvatarProvider = Depends(get_avatar_provider),
) -> dict:
    """List available Beyond Presence avatars for this account."""
    avatars = await avatar_provider.list_avatars()
    return {
        "provider": "Beyond Presence",
        "avatars": [
            {
                "id": a.get("id"),
                "name": a.get("name"),
                "status": a.get("status"),
                "visibility": a.get("visibility"),
            }
            for a in avatars
            if a.get("id")
        ],
    }


@router.post(
    "/{session_id}/video-session",
    response_model=VideoSessionResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def create_video_session(
    payload: VideoSessionRequest,
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
    interview_service: InterviewService = Depends(get_interview_service),
    avatar_provider: AvatarProvider = Depends(get_avatar_provider),
) -> VideoSessionResponse:
    """Create an AI avatar interview session via the Beyond Presence adapter."""
    if session.status == SessionStatus.COMPLETED:
        raise AppError(
            code="INVALID_SESSION_STATE",
            message="Cannot create a video session for a completed interview.",
            status_code=status.HTTP_409_CONFLICT,
        )

    if not payload.consent_confirmed and not session.video_consent_given:
        raise AppError(
            code="CONSENT_REQUIRED",
            message=(
                "Please confirm your consent before starting audio/video transmission to "
                "the AI avatar provider."
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    current_state = interview_service.get_current_state(session)
    if not current_state.current_question:
        raise AppError(
            code="INTERVIEW_PLAN_REQUIRED",
            message="Please generate an interview plan before starting video mode.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    planned_questions = [q.question_text for q in repo.list_questions(session.id)]
    result = await avatar_provider.create_session(
        session_id=session.id,
        candidate_name=session.candidate_name,
        target_role=session.target_role,
        opening_question=current_state.current_question.question_text,
        planned_questions=planned_questions,
        avatar_config=payload.avatar_config,
    )

    session.mode = InterviewMode.VIDEO
    session.video_consent_given = True
    session.video_session_id = result["video_session_id"]
    if session.status == SessionStatus.READY:
        session.status = SessionStatus.ACTIVE
    repo.save_session(session)

    return VideoSessionResponse(
        session_id=session.id,
        video_session_id=result["video_session_id"],
        status=result["status"],
        current_question_text=current_state.current_question.question_text,
        stream_url=result.get("stream_url"),
        join_token=result.get("join_token"),
        fallback_available=True,
        message="AI-generated avatar session ready. Allow camera/microphone access to start speaking.",
    )
