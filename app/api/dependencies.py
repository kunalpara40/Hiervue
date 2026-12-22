"""FastAPI dependencies for repositories, services, rate limiting, and session isolation."""

from datetime import datetime, timezone

from fastapi import Depends, Header, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rate_limit import InMemoryRateLimiter
from app.core.security import verify_session_token
from app.models.entities import InterviewSession
from app.repositories.interview_repository import InterviewRepository
from app.services.avatar_service import AvatarProvider, BeyondPresenceAdapter
from app.services.evaluation_service import EvaluationService
from app.services.groq_service import GroqService
from app.services.interview_service import InterviewService
from app.services.resume_service import ResumeService

rate_limiter = InMemoryRateLimiter(
    max_requests=get_settings().rate_limit_requests_per_minute,
    window_seconds=60,
)


def get_repo(db: Session = Depends(get_db)) -> InterviewRepository:
    return InterviewRepository(db)


def get_groq_service(settings: Settings = Depends(get_settings)) -> GroqService:
    return GroqService(settings)


def get_resume_service(settings: Settings = Depends(get_settings)) -> ResumeService:
    return ResumeService(settings)


def get_avatar_provider(settings: Settings = Depends(get_settings)) -> AvatarProvider:
    return BeyondPresenceAdapter(settings)


def get_interview_service(
    repo: InterviewRepository = Depends(get_repo),
    groq: GroqService = Depends(get_groq_service),
    settings: Settings = Depends(get_settings),
) -> InterviewService:
    return InterviewService(repo=repo, groq=groq, settings=settings)


def get_evaluation_service(
    repo: InterviewRepository = Depends(get_repo),
    groq: GroqService = Depends(get_groq_service),
) -> EvaluationService:
    return EvaluationService(repo=repo, groq=groq)


def enforce_rate_limit(request: Request) -> None:
    """Apply basic per-client IP rate limiting to sensitive endpoints."""
    client_host = request.client.host if request.client else "unknown"
    rate_limiter.check(client_host)


def _extract_session_token(
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> str | None:
    if x_session_token and x_session_token.strip():
        return x_session_token.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def get_authorized_session(
    session_id: str,
    repo: InterviewRepository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
    token: str | None = Depends(_extract_session_token),
) -> InterviewSession:
    """Fetch a session and verify the caller owns it via session token (Section 13 #7)."""
    session = repo.get_session(session_id)
    if not session:
        raise AppError(
            code="SESSION_NOT_FOUND",
            message="Interview session was not found or has been deleted.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if session.expires_at is not None:
        exp = session.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > exp:
            raise AppError(
                code="SESSION_EXPIRED",
                message="This interview session has expired. Please start a new session.",
                status_code=status.HTTP_410_GONE,
            )

    if not token or not verify_session_token(token, session.session_token_hash, settings.secret_key):
        raise AppError(
            code="UNAUTHORIZED_SESSION",
            message="Valid session token required to access this interview session.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    return session
