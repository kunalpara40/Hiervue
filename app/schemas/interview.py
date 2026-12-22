"""Pydantic schemas for interview planning, state, and answers."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.entities import InterviewMode, SessionStatus

QuestionCategory = Literal[
    "introduction",
    "role_knowledge",
    "project_discussion",
    "problem_solving",
    "behavioural",
    "closing",
    "follow_up",
]

DifficultyLevel = Literal["easy", "medium", "hard"]


class InterviewPlanRequest(BaseModel):
    """Request to generate a role- and resume-aware interview plan (FR-12)."""

    num_questions: int = Field(default=6, ge=3, le=12)
    difficulty: DifficultyLevel = "medium"
    max_followups: int = Field(default=3, ge=0, le=6)


class GeneratedQuestionItem(BaseModel):
    """Single generated question validated from Groq output."""

    category: str = Field(..., min_length=1, max_length=80)
    question: str = Field(..., min_length=10, max_length=1000)
    difficulty: DifficultyLevel = "medium"
    evaluation_criteria: list[str] = Field(default_factory=list, max_length=8)


class InterviewPlanLLMOutput(BaseModel):
    """Structured LLM output for the interview plan."""

    questions: list[GeneratedQuestionItem] = Field(..., min_length=1, max_length=15)


class InterviewQuestionResponse(BaseModel):
    """Public question representation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    sequence_number: int
    category: str
    question_text: str
    difficulty: str
    is_followup: bool = False
    parent_question_id: str | None = None
    evaluation_criteria: list[str] = Field(default_factory=list)


class InterviewPlanResponse(BaseModel):
    """Generated interview plan returned to client."""

    session_id: str
    status: SessionStatus
    difficulty: str
    max_followups: int
    questions: list[InterviewQuestionResponse]


class InterviewStartRequest(BaseModel):
    """Start the interview in text or video mode (FR-11)."""

    mode: InterviewMode = InterviewMode.TEXT
    video_consent: bool = False


class TranscriptItem(BaseModel):
    """Question-answer pair for UI recovery (FR-20)."""

    question_id: str
    sequence_number: int
    category: str
    question_text: str
    is_followup: bool = False
    answer_text: str | None = None
    submitted_at: datetime | None = None


class InterviewProgress(BaseModel):
    answered_count: int
    total_questions: int
    remaining_questions: int
    followups_used: int
    max_followups: int
    percent_complete: int


class CurrentInterviewResponse(BaseModel):
    """Current question, progress, and saved transcript."""

    session_id: str
    mode: InterviewMode
    status: SessionStatus
    current_question: InterviewQuestionResponse | None = None
    progress: InterviewProgress
    transcript: list[TranscriptItem] = Field(default_factory=list)


class AnswerSubmitRequest(BaseModel):
    """Submit a candidate's text or transcribed answer (FR-18)."""

    question_id: str | None = None
    answer_text: str = Field(..., min_length=1, max_length=10000)
    duration_seconds: int | None = Field(default=None, ge=0, le=3600)

    @field_validator("answer_text")
    @classmethod
    def reject_blank_answer(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Please enter an answer before submitting.")
        return trimmed


class FollowupDecisionLLMOutput(BaseModel):
    """Structured LLM decision on whether to ask a follow-up question (FR-15)."""

    ask_followup: bool = False
    followup_question: str | None = None
    evaluation_criteria: list[str] = Field(default_factory=list)
    updated_summary: str = ""
    interviewer_acknowledgement: str = ""


class AnswerSubmitResponse(BaseModel):
    """Response returned after saving an answer and advancing state."""

    session_id: str
    saved_answer_id: str
    answered_question_id: str
    interviewer_message: str = ""
    followup_asked: bool = False
    interview_finished: bool = False
    next_question: InterviewQuestionResponse | None = None
    progress: InterviewProgress
    status: SessionStatus


class NextQuestionResponse(BaseModel):
    """Response for POST /interview/next."""

    session_id: str
    status: SessionStatus
    interview_finished: bool
    current_question: InterviewQuestionResponse | None = None
    progress: InterviewProgress
