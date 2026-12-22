"""Rubric-based evaluation and transparent backend score calculation (PRD Section 6)."""

import logging
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from fastapi import status

from app.core.exceptions import AppError
from app.models.entities import InterviewAnswer, InterviewQuestion, InterviewReport, InterviewSession
from app.repositories.interview_repository import InterviewRepository
from app.schemas.evaluation import AnswerEvaluationLLMOutput, QuestionFeedbackItem
from app.services.groq_service import GroqService

logger = logging.getLogger(__name__)

# Transparent rubric weights from PRD Section 6 (must sum to 1.00)
RUBRIC_WEIGHTS: dict[str, float] = {
    "relevance": 0.20,
    "role_knowledge": 0.30,
    "reasoning": 0.20,
    "clarity": 0.15,
    "evidence": 0.15,
}

PRACTICE_DISCLAIMER = (
    "This score is a practice estimate generated from your interview transcript using a transparent "
    "rubric. It is intended for interview preparation only and is not a hiring decision, "
    "psychometric assessment, or prediction of job performance."
)


def compute_weighted_answer_score(dimension_ratings: dict[str, int]) -> float:
    """Convert 0-5 dimension ratings to a validated 0-100 weighted score."""
    total = 0.0
    for dim, weight in RUBRIC_WEIGHTS.items():
        if dim not in dimension_ratings:
            raise ValueError(f"Missing required rubric dimension: {dim}")
        raw = dimension_ratings[dim]
        if not isinstance(raw, (int, float)) or raw < 0 or raw > 5:
            raise ValueError(f"Invalid rating for {dim}: {raw} (expected 0-5)")
        dim_pct = (raw / 5.0) * 100.0
        total += dim_pct * weight
    return round(max(0.0, min(100.0, total)), 2)


def interpret_score(score: float) -> str:
    """Map 0-100 practice score to PRD Section 6.2 label."""
    if score >= 90.0:
        return "Excellent"
    if score >= 75.0:
        return "Very good"
    if score >= 60.0:
        return "Good"
    if score >= 40.0:
        return "Needs improvement"
    return "More practice needed"


def aggregate_report_scores(
    evaluated_items: list[tuple[InterviewQuestion, InterviewAnswer, dict[str, Any]]],
) -> tuple[Decimal, str, dict[str, float], dict[str, float]]:
    """Aggregate validated per-answer scores deterministically on the backend."""
    if not evaluated_items:
        return Decimal("0.00"), interpret_score(0.0), {}, {k: 0.0 for k in RUBRIC_WEIGHTS}

    answer_scores: list[float] = []
    dim_totals: dict[str, float] = {k: 0.0 for k in RUBRIC_WEIGHTS}
    category_buckets: dict[str, list[float]] = {}

    for question, _answer, evaluation in evaluated_items:
        ratings: dict[str, int] = evaluation["scores"]
        weighted = compute_weighted_answer_score(ratings)
        answer_scores.append(weighted)

        for dim in RUBRIC_WEIGHTS:
            dim_totals[dim] += (ratings[dim] / 5.0) * 100.0

        cat = question.category
        category_buckets.setdefault(cat, []).append(weighted)

    count = len(evaluated_items)
    overall_float = round(sum(answer_scores) / count, 2)
    overall_decimal = Decimal(str(overall_float)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    dimension_scores = {dim: round(val / count, 2) for dim, val in dim_totals.items()}
    category_scores = {
        cat: round(sum(vals) / len(vals), 2) for cat, vals in category_buckets.items()
    }
    return overall_decimal, interpret_score(float(overall_decimal)), category_scores, dimension_scores


class EvaluationService:
    """Evaluates interview transcripts and generates reproducible reports."""

    def __init__(self, repo: InterviewRepository, groq: GroqService) -> None:
        self.repo = repo
        self.groq = groq

    async def generate_report(
        self,
        session: InterviewSession,
        *,
        force_regenerate: bool = False,
    ) -> InterviewReport:
        """Evaluate unanswered evaluations and persist final report (idempotent)."""
        existing_report = self.repo.get_report(session.id)
        if existing_report and not force_regenerate:
            return existing_report

        questions = self.repo.list_questions(session.id)
        answers = self.repo.list_answers(session.id)
        answers_by_q = {a.question_id: a for a in answers}

        if not answers:
            raise AppError(
                code="NO_ANSWERS_TO_EVALUATE",
                message="No submitted answers were found for this interview session.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        evaluated_items: list[tuple[InterviewQuestion, InterviewAnswer, dict[str, Any]]] = []
        question_feedback: list[dict[str, Any]] = []

        for question in questions:
            answer = answers_by_q.get(question.id)
            if not answer or not answer.answer_text.strip():
                continue

            if answer.evaluation and not force_regenerate:
                validated = AnswerEvaluationLLMOutput.model_validate(answer.evaluation)
            else:
                validated = await self.groq.evaluate_answer(
                    session_id=session.id,
                    target_role=session.target_role,
                    category=question.category,
                    question_text=question.question_text,
                    evaluation_criteria=question.evaluation_criteria,
                    answer_text=answer.answer_text,
                )
                ratings = validated.scores.model_dump()
                weighted = compute_weighted_answer_score(ratings)
                eval_record = {
                    "scores": ratings,
                    "weighted_score": weighted,
                    "strengths": validated.strengths,
                    "improvements": validated.improvements,
                    "feedback": validated.feedback,
                }
                self.repo.save_answer_evaluation(answer, eval_record)

            ratings_dict = validated.scores.model_dump()
            weighted_score = compute_weighted_answer_score(ratings_dict)
            eval_dict = {
                "scores": ratings_dict,
                "weighted_score": weighted_score,
                "strengths": validated.strengths,
                "improvements": validated.improvements,
                "feedback": validated.feedback,
            }
            evaluated_items.append((question, answer, eval_dict))
            question_feedback.append(
                QuestionFeedbackItem(
                    question_id=question.id,
                    sequence_number=question.sequence_number,
                    category=question.category,
                    question_text=question.question_text,
                    answer_text=answer.answer_text,
                    is_followup=question.is_followup,
                    weighted_score=weighted_score,
                    dimension_ratings=ratings_dict,
                    strengths=validated.strengths,
                    improvements=validated.improvements,
                    feedback=validated.feedback,
                ).model_dump()
            )

        overall_decimal, score_label, category_scores, dimension_scores = aggregate_report_scores(
            evaluated_items
        )

        # Synthesize concise final report commentary
        digest = [
            {
                "category": item["category"],
                "weighted_score": item["weighted_score"],
                "strengths": item["strengths"],
                "improvements": item["improvements"],
            }
            for item in question_feedback
        ]
        summary = await self.groq.generate_final_summary(
            session_id=session.id,
            target_role=session.target_role,
            overall_score=float(overall_decimal),
            dimension_scores=dimension_scores,
            per_question_digest=digest,
        )

        # Fall back to aggregated per-answer points if summary returned empty lists
        strengths = summary.strengths or _dedupe_flatten(
            [item["strengths"] for item in question_feedback], limit=6
        )
        improvements = summary.improvements or _dedupe_flatten(
            [item["improvements"] for item in question_feedback], limit=6
        )
        recommendations = summary.recommendations or [
            f"Practise structured answers in {cat.replace('_', ' ')} for {session.target_role}."
            for cat in category_scores
        ]
        preparation_plan = summary.preparation_plan or [
            "Review the lowest-scoring rubric dimensions from this report.",
            "Draft STAR-format examples from your resume projects and experience.",
            "Re-run a focused mock interview session to measure improvement.",
        ]

        report = self.repo.upsert_report(
            session_id=session.id,
            overall_score=overall_decimal,
            score_label=score_label,
            category_scores=category_scores,
            dimension_scores=dimension_scores,
            strengths=strengths,
            improvements=improvements,
            question_feedback=question_feedback,
            recommendations=recommendations,
            preparation_plan=preparation_plan,
            disclaimer=PRACTICE_DISCLAIMER,
        )
        logger.info(
            "Report generated session_id=%s score=%s label=%s",
            session.id,
            overall_decimal,
            score_label,
        )
        return report


def _dedupe_flatten(lists: list[list[str]], limit: int = 6) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for sublist in lists:
        for item in sublist:
            key = item.strip().lower()
            if key and key not in seen:
                seen.add(key)
                result.append(item.strip())
                if len(result) >= limit:
                    return result
    return result
