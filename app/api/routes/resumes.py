"""Resume upload, retrieval, and profile correction routes (FR-04..FR-09)."""

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.api.dependencies import (
    enforce_rate_limit,
    get_authorized_session,
    get_groq_service,
    get_repo,
    get_resume_service,
)
from app.core.exceptions import AppError
from app.models.entities import InterviewSession, SessionStatus
from app.repositories.interview_repository import InterviewRepository
from app.schemas.resume import (
    ResumeProfilePatchRequest,
    ResumeProfileResponse,
    StructuredResumeProfile,
)
from app.services.groq_service import GroqService
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/sessions", tags=["Resumes"])


def _to_response(profile) -> ResumeProfileResponse:
    return ResumeProfileResponse(
        id=profile.id,
        session_id=profile.session_id,
        original_filename=profile.original_filename,
        structured_profile=StructuredResumeProfile.model_validate(profile.structured_profile),
        text_char_count=len(profile.extracted_text or ""),
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.post(
    "/{session_id}/resume",
    response_model=ResumeProfileResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
async def upload_resume(
    file: UploadFile = File(...),
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
    resume_service: ResumeService = Depends(get_resume_service),
    groq: GroqService = Depends(get_groq_service),
) -> ResumeProfileResponse:
    """Upload a PDF resume, extract text, and generate a structured profile via Groq."""
    if session.status == SessionStatus.COMPLETED:
        raise AppError(
            code="INVALID_SESSION_STATE",
            message="Cannot upload a resume to a completed session.",
            status_code=status.HTTP_409_CONFLICT,
        )

    display_name, extracted_text = await resume_service.process_upload(file, session.id)
    structured = await groq.extract_resume_profile(
        session_id=session.id,
        target_role=session.target_role,
        resume_text=extracted_text,
    )

    profile = repo.upsert_resume_profile(
        session_id=session.id,
        original_filename=display_name,
        extracted_text=extracted_text,
        structured_profile=structured.model_dump(),
    )
    if session.status == SessionStatus.CREATED:
        session.status = SessionStatus.RESUME_UPLOADED
        repo.save_session(session)

    return _to_response(profile)


@router.get("/{session_id}/resume-profile", response_model=ResumeProfileResponse)
def get_resume_profile(
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
) -> ResumeProfileResponse:
    """Retrieve the extracted structured resume profile."""
    profile = repo.get_resume_profile(session.id)
    if not profile:
        raise AppError(
            code="RESUME_NOT_FOUND",
            message="No resume has been uploaded for this session yet.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return _to_response(profile)


@router.patch("/{session_id}/resume-profile", response_model=ResumeProfileResponse)
def patch_resume_profile(
    payload: ResumeProfilePatchRequest,
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
) -> ResumeProfileResponse:
    """Correct obvious extraction errors in the structured resume profile (FR-09)."""
    if session.status == SessionStatus.COMPLETED:
        raise AppError(
            code="INVALID_SESSION_STATE",
            message="Cannot edit the resume profile of a completed session.",
            status_code=status.HTTP_409_CONFLICT,
        )

    profile = repo.get_resume_profile(session.id)
    if not profile:
        raise AppError(
            code="RESUME_NOT_FOUND",
            message="No resume has been uploaded for this session yet.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    current = dict(profile.structured_profile or {})
    updates = payload.model_dump(exclude_unset=True)
    current.update(updates)
    validated = StructuredResumeProfile.model_validate(current)

    profile.structured_profile = validated.model_dump()
    repo.save_resume_profile(profile)
    return _to_response(profile)
