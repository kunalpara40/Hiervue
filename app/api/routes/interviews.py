"""Interview planning, lifecycle, answer submission, and completion routes."""

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    enforce_rate_limit,
    get_authorized_session,
    get_evaluation_service,
    get_interview_service,
    get_repo,
)
from app.api.routes.reports import serialize_report
from app.models.entities import InterviewSession
from app.repositories.interview_repository import InterviewRepository
from app.schemas.evaluation import InterviewReportResponse
from app.schemas.interview import (
    AnswerSubmitRequest,
    AnswerSubmitResponse,
    CurrentInterviewResponse,
    InterviewPlanRequest,
    InterviewPlanResponse,
    InterviewQuestionResponse,
    InterviewStartRequest,
    NextQuestionResponse,
)
from app.schemas.session import SessionResponse
from app.services.evaluation_service import EvaluationService
from app.services.interview_service import InterviewService

router = APIRouter(prefix="/sessions", tags=["Interviews"])


@router.post(
    "/{session_id}/interview-plan",
    response_model=InterviewPlanResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def create_interview_plan(
    payload: InterviewPlanRequest,
    session: InterviewSession = Depends(get_authorized_session),
    interview_service: InterviewService = Depends(get_interview_service),
) -> InterviewPlanResponse:
    """Generate a tailored interview plan based on target role and resume profile."""
    questions = await interview_service.generate_plan(session, payload)
    return InterviewPlanResponse(
        session_id=session.id,
        status=session.status,
        difficulty=session.difficulty,
        max_followups=session.max_followups,
        questions=[InterviewQuestionResponse.model_validate(q) for q in questions],
    )


@router.get("/{session_id}/interview-plan", response_model=InterviewPlanResponse)
def get_interview_plan(
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
) -> InterviewPlanResponse:
    """Retrieve the current interview plan for this session."""
    questions = repo.list_questions(session.id)
    return InterviewPlanResponse(
        session_id=session.id,
        status=session.status,
        difficulty=session.difficulty,
        max_followups=session.max_followups,
        questions=[InterviewQuestionResponse.model_validate(q) for q in questions],
    )


@router.post("/{session_id}/interview/start", response_model=SessionResponse)
def start_interview(
    payload: InterviewStartRequest,
    session: InterviewSession = Depends(get_authorized_session),
    interview_service: InterviewService = Depends(get_interview_service),
) -> SessionResponse:
    """Start the interview in text or video mode."""
    updated = interview_service.start_interview(session, payload.mode, payload.video_consent)
    return SessionResponse.model_validate(updated)


@router.get("/{session_id}/interview/current", response_model=CurrentInterviewResponse)
def get_current_interview(
    session: InterviewSession = Depends(get_authorized_session),
    interview_service: InterviewService = Depends(get_interview_service),
) -> CurrentInterviewResponse:
    """Get current question, progress, and saved transcript."""
    return interview_service.get_current_state(session)


@router.post(
    "/{session_id}/answers",
    response_model=AnswerSubmitResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def submit_answer(
    payload: AnswerSubmitRequest,
    session: InterviewSession = Depends(get_authorized_session),
    interview_service: InterviewService = Depends(get_interview_service),
) -> AnswerSubmitResponse:
    """Submit a text or transcribed answer and receive the next question or follow-up."""
    return await interview_service.submit_answer(session, payload)


@router.post("/{session_id}/interview/next", response_model=NextQuestionResponse)
def get_next_question(
    session: InterviewSession = Depends(get_authorized_session),
    interview_service: InterviewService = Depends(get_interview_service),
) -> NextQuestionResponse:
    """Fetch the next pending question or follow-up."""
    return interview_service.get_next_question(session)


@router.post(
    "/{session_id}/interview/complete",
    response_model=InterviewReportResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def complete_interview(
    session: InterviewSession = Depends(get_authorized_session),
    interview_service: InterviewService = Depends(get_interview_service),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> InterviewReportResponse:
    """Complete the interview and trigger rubric-based evaluation (idempotent)."""
    report = await evaluation_service.generate_report(session, force_regenerate=False)
    interview_service.mark_completed(session)
    return serialize_report(report)
