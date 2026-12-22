"""Report retrieval, retry, and PDF export routes (FR-28..FR-31)."""

from fastapi import APIRouter, Depends, status
from fastapi.responses import Response

from app.api.dependencies import (
    enforce_rate_limit,
    get_authorized_session,
    get_evaluation_service,
    get_repo,
)
from app.core.exceptions import AppError
from app.models.entities import InterviewReport, InterviewSession
from app.repositories.interview_repository import InterviewRepository
from app.schemas.evaluation import InterviewReportResponse, QuestionFeedbackItem
from app.services.evaluation_service import RUBRIC_WEIGHTS, EvaluationService
from app.services.pdf_export_service import build_report_pdf_bytes

router = APIRouter(prefix="/sessions", tags=["Reports"])


def serialize_report(report: InterviewReport) -> InterviewReportResponse:
    """Convert ORM InterviewReport into validated API response."""
    return InterviewReportResponse(
        id=report.id,
        session_id=report.session_id,
        overall_score=float(report.overall_score),
        score_label=report.score_label,
        category_scores=report.category_scores,
        dimension_scores=report.dimension_scores,
        rubric_weights=RUBRIC_WEIGHTS,
        strengths=report.strengths,
        improvements=report.improvements,
        question_feedback=[
            QuestionFeedbackItem.model_validate(item) for item in report.question_feedback
        ],
        recommendations=report.recommendations,
        preparation_plan=report.preparation_plan,
        disclaimer=report.disclaimer,
        generated_at=report.generated_at,
    )


@router.get("/{session_id}/report", response_model=InterviewReportResponse)
def get_report(
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
) -> InterviewReportResponse:
    """Retrieve the final evaluation report for a session."""
    report = repo.get_report(session.id)
    if not report:
        raise AppError(
            code="REPORT_NOT_FOUND",
            message="No evaluation report is available yet. Complete the interview first.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return serialize_report(report)


@router.post(
    "/{session_id}/report/retry",
    response_model=InterviewReportResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def retry_report_generation(
    session: InterviewSession = Depends(get_authorized_session),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> InterviewReportResponse:
    """Retry or regenerate report evaluation while keeping saved answers intact."""
    report = await evaluation_service.generate_report(session, force_regenerate=True)
    return serialize_report(report)


@router.get("/{session_id}/report/pdf")
def download_report_pdf(
    session: InterviewSession = Depends(get_authorized_session),
    repo: InterviewRepository = Depends(get_repo),
) -> Response:
    """Download the final interview report as a PDF (FR-31)."""
    report = repo.get_report(session.id)
    if not report:
        raise AppError(
            code="REPORT_NOT_FOUND",
            message="No evaluation report is available to export yet.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    pdf_bytes = build_report_pdf_bytes(session, report)
    filename = f"interviewai-report-{session.id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
