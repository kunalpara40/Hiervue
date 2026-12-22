"""Interview lifecycle, state transitions, and question orchestration."""

import logging
from datetime import datetime, timezone

from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.models.entities import (
    InterviewMode,
    InterviewQuestion,
    InterviewSession,
    SessionStatus,
)
from app.repositories.interview_repository import InterviewRepository
from app.schemas.interview import (
    AnswerSubmitRequest,
    AnswerSubmitResponse,
    CurrentInterviewResponse,
    InterviewPlanRequest,
    InterviewProgress,
    InterviewQuestionResponse,
    NextQuestionResponse,
    TranscriptItem,
)
from app.services.groq_service import GroqService

logger = logging.getLogger(__name__)


def _build_progress(
    session: InterviewSession,
    questions: list[InterviewQuestion],
    answered_ids: set[str],
) -> InterviewProgress:
    total = len(questions)
    answered = sum(1 for q in questions if q.id in answered_ids)
    remaining = max(0, total - answered)
    pct = int(round((answered / total) * 100)) if total > 0 else 0
    return InterviewProgress(
        answered_count=answered,
        total_questions=total,
        remaining_questions=remaining,
        followups_used=session.followups_used,
        max_followups=session.max_followups,
        percent_complete=pct,
    )


def _find_next_unanswered(
    questions: list[InterviewQuestion],
    answered_ids: set[str],
) -> InterviewQuestion | None:
    for q in questions:
        if q.id not in answered_ids:
            return q
    return None


class InterviewService:
    """Manages interview planning, start, answer submission, follow-ups, and state."""

    def __init__(
        self,
        repo: InterviewRepository,
        groq: GroqService,
        settings: Settings,
    ) -> None:
        self.repo = repo
        self.groq = groq
        self.settings = settings

    async def generate_plan(
        self,
        session: InterviewSession,
        payload: InterviewPlanRequest,
    ) -> list[InterviewQuestion]:
        """Create a tailored interview plan from the candidate's role and resume profile."""
        if session.status == SessionStatus.COMPLETED:
            raise AppError(
                code="INVALID_SESSION_STATE",
                message="Cannot regenerate a plan for a completed interview session.",
                status_code=status.HTTP_409_CONFLICT,
            )

        profile = self.repo.get_resume_profile(session.id)
        if not profile:
            raise AppError(
                code="RESUME_REQUIRED",
                message="Please upload and analyse a resume before generating an interview plan.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        llm_plan = await self.groq.generate_interview_plan(
            session_id=session.id,
            candidate_name=session.candidate_name,
            target_role=session.target_role,
            role_description=session.role_description,
            resume_profile=profile.structured_profile,
            num_questions=payload.num_questions,
            difficulty=payload.difficulty,
        )

        questions_data = [
            {
                "category": q.category,
                "question_text": q.question,
                "difficulty": q.difficulty,
                "evaluation_criteria": q.evaluation_criteria,
                "is_followup": False,
            }
            for q in llm_plan.questions[: payload.num_questions]
        ]

        created = self.repo.replace_questions(session_id=session.id, questions_data=questions_data)
        session.difficulty = payload.difficulty
        session.max_followups = payload.max_followups
        session.followups_used = 0
        session.current_question_index = 0
        session.conversation_summary = ""
        session.status = SessionStatus.READY
        self.repo.save_session(session)

        logger.info("Interview plan created session_id=%s count=%d", session.id, len(created))
        return created

    def start_interview(
        self,
        session: InterviewSession,
        mode: InterviewMode,
        video_consent: bool,
    ) -> InterviewSession:
        """Transition session to active mode after ensuring a plan exists."""
        if session.status == SessionStatus.COMPLETED:
            raise AppError(
                code="INVALID_SESSION_STATE",
                message="This interview session has already been completed.",
                status_code=status.HTTP_409_CONFLICT,
            )

        questions = self.repo.list_questions(session.id)
        if not questions:
            raise AppError(
                code="INTERVIEW_PLAN_REQUIRED",
                message="Please generate an interview plan before starting the interview.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if mode == InterviewMode.VIDEO and not video_consent:
            raise AppError(
                code="CONSENT_REQUIRED",
                message="Please confirm consent before starting a video interview session.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        session.mode = mode
        session.video_consent_given = session.video_consent_given or video_consent
        session.status = SessionStatus.ACTIVE
        return self.repo.save_session(session)

    def get_current_state(self, session: InterviewSession) -> CurrentInterviewResponse:
        """Return current question, progress, and saved transcript (supports refresh recovery)."""
        questions = self.repo.list_questions(session.id)
        answers = self.repo.list_answers(session.id)
        answers_by_q = {a.question_id: a for a in answers}
        answered_ids = set(answers_by_q.keys())

        current_q = (
            _find_next_unanswered(questions, answered_ids)
            if session.status in {SessionStatus.ACTIVE, SessionStatus.READY}
            else None
        )
        progress = _build_progress(session, questions, answered_ids)

        transcript: list[TranscriptItem] = []
        for q in questions:
            ans = answers_by_q.get(q.id)
            if ans is not None:
                transcript.append(
                    TranscriptItem(
                        question_id=q.id,
                        sequence_number=q.sequence_number,
                        category=q.category,
                        question_text=q.question_text,
                        is_followup=q.is_followup,
                        answer_text=ans.answer_text,
                        submitted_at=ans.submitted_at,
                    )
                )

        return CurrentInterviewResponse(
            session_id=session.id,
            mode=session.mode,
            status=session.status,
            current_question=(
                InterviewQuestionResponse.model_validate(current_q) if current_q else None
            ),
            progress=progress,
            transcript=transcript,
        )

    async def submit_answer(
        self,
        session: InterviewSession,
        payload: AnswerSubmitRequest,
    ) -> AnswerSubmitResponse:
        """Persist candidate answer BEFORE asking LLM for optional follow-up (Section 12.2)."""
        if session.status != SessionStatus.ACTIVE:
            raise AppError(
                code="INVALID_SESSION_STATE",
                message="This interview session is not active.",
                status_code=status.HTTP_409_CONFLICT,
            )

        if len(payload.answer_text) > self.settings.max_answer_length:
            raise AppError(
                code="ANSWER_TOO_LONG",
                message=(
                    f"Answer exceeds the maximum length of {self.settings.max_answer_length} characters."
                ),
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        questions = self.repo.list_questions(session.id)
        answers = self.repo.list_answers(session.id)
        answered_ids = {a.question_id for a in answers}

        current_q = _find_next_unanswered(questions, answered_ids)
        if not current_q:
            raise AppError(
                code="NO_PENDING_QUESTION",
                message="All planned questions have already been answered. Please complete the interview.",
                status_code=status.HTTP_409_CONFLICT,
            )

        if payload.question_id and payload.question_id != current_q.id:
            raise AppError(
                code="QUESTION_MISMATCH",
                message="The submitted answer does not match the current active question.",
                status_code=status.HTTP_409_CONFLICT,
            )

        # Persist answer first so work is never lost if LLM call fails
        saved_answer = self.repo.create_answer(
            session_id=session.id,
            question_id=current_q.id,
            answer_text=payload.answer_text,
            duration_seconds=payload.duration_seconds,
        )
        answered_ids.add(current_q.id)

        followup_asked = False
        interviewer_message = "Thank you for your answer. Let's continue to the next question."
        followups_remaining = max(0, session.max_followups - session.followups_used)

        # Decide whether to insert a follow-up question (gracefully degrade on LLM failure)
        if self.settings.groq_configured and current_q.category != "closing":
            try:
                decision = await self.groq.decide_followup(
                    session_id=session.id,
                    target_role=session.target_role,
                    current_question=current_q.question_text,
                    evaluation_criteria=current_q.evaluation_criteria,
                    answer_text=payload.answer_text,
                    conversation_summary=session.conversation_summary,
                    followups_remaining=followups_remaining,
                    is_current_followup=current_q.is_followup,
                )
                if decision.interviewer_acknowledgement.strip():
                    interviewer_message = decision.interviewer_acknowledgement.strip()
                if decision.updated_summary.strip():
                    session.conversation_summary = decision.updated_summary.strip()[:1000]

                if (
                    decision.ask_followup
                    and decision.followup_question
                    and followups_remaining > 0
                    and not current_q.is_followup
                ):
                    self.repo.insert_followup_question(
                        session_id=session.id,
                        after_sequence_number=current_q.sequence_number,
                        parent_question_id=current_q.id,
                        question_text=decision.followup_question.strip(),
                        difficulty=current_q.difficulty,
                        evaluation_criteria=decision.evaluation_criteria
                        or current_q.evaluation_criteria,
                    )
                    session.followups_used += 1
                    followup_asked = True
            except AppError as exc:
                logger.warning(
                    "Follow-up skipped after LLM error session_id=%s code=%s",
                    session.id,
                    exc.code,
                )

        updated_questions = self.repo.list_questions(session.id)
        next_q = _find_next_unanswered(updated_questions, answered_ids)
        session.current_question_index = len(answered_ids)
        self.repo.save_session(session)

        progress = _build_progress(session, updated_questions, answered_ids)
        return AnswerSubmitResponse(
            session_id=session.id,
            saved_answer_id=saved_answer.id,
            answered_question_id=current_q.id,
            interviewer_message=interviewer_message,
            followup_asked=followup_asked,
            interview_finished=next_q is None,
            next_question=InterviewQuestionResponse.model_validate(next_q) if next_q else None,
            progress=progress,
            status=session.status,
        )

    def get_next_question(self, session: InterviewSession) -> NextQuestionResponse:
        """Return the next unanswered question (POST /interview/next)."""
        if session.status not in {SessionStatus.ACTIVE, SessionStatus.READY}:
            raise AppError(
                code="INVALID_SESSION_STATE",
                message="This interview session is not active.",
                status_code=status.HTTP_409_CONFLICT,
            )

        questions = self.repo.list_questions(session.id)
        answers = self.repo.list_answers(session.id)
        answered_ids = {a.question_id for a in answers}
        next_q = _find_next_unanswered(questions, answered_ids)
        progress = _build_progress(session, questions, answered_ids)
        return NextQuestionResponse(
            session_id=session.id,
            status=session.status,
            interview_finished=next_q is None,
            current_question=InterviewQuestionResponse.model_validate(next_q) if next_q else None,
            progress=progress,
        )

    def mark_completed(self, session: InterviewSession) -> InterviewSession:
        """Transition session to completed state idempotently."""
        if session.status != SessionStatus.COMPLETED:
            session.status = SessionStatus.COMPLETED
            session.completed_at = datetime.now(timezone.utc)
            self.repo.save_session(session)
        return session
