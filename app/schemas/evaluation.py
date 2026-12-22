"""Pydantic schemas for rubric evaluation and final report (PRD Section 6)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DimensionScoresRaw(BaseModel):
    """0-5 rating for each rubric dimension per answer."""

    relevance: int = Field(..., ge=0, le=5)
    role_knowledge: int = Field(..., ge=0, le=5)
    reasoning: int = Field(..., ge=0, le=5)
    clarity: int = Field(..., ge=0, le=5)
    evidence: int = Field(..., ge=0, le=5)


class AnswerEvaluationLLMOutput(BaseModel):
    """Validated per-answer evaluation returned by Groq."""

    scores: DimensionScoresRaw
    strengths: list[str] = Field(default_factory=list, max_length=6)
    improvements: list[str] = Field(default_factory=list, max_length=6)
    feedback: str = Field(..., min_length=5, max_length=2000)


class FinalSummaryLLMOutput(BaseModel):
    """Validated synthesis report commentary returned by Groq."""

    strengths: list[str] = Field(default_factory=list, max_length=8)
    improvements: list[str] = Field(default_factory=list, max_length=8)
    recommendations: list[str] = Field(default_factory=list, max_length=8)
    preparation_plan: list[str] = Field(default_factory=list, max_length=8)


class QuestionFeedbackItem(BaseModel):
    """Detailed per-question evaluation in the final report."""

    question_id: str
    sequence_number: int
    category: str
    question_text: str
    answer_text: str
    is_followup: bool = False
    weighted_score: float = Field(..., ge=0, le=100)
    dimension_ratings: dict[str, int]
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    feedback: str


class InterviewReportResponse(BaseModel):
    """Final interview evaluation report (FR-28, FR-29)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    overall_score: float = Field(..., ge=0, le=100)
    score_label: str
    category_scores: dict[str, float]
    dimension_scores: dict[str, float]
    rubric_weights: dict[str, float]
    strengths: list[str]
    improvements: list[str]
    question_feedback: list[QuestionFeedbackItem]
    recommendations: list[str]
    preparation_plan: list[str]
    disclaimer: str
    generated_at: datetime
