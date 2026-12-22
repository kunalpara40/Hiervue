"""Data access layer for sessions, resumes, questions, answers, and reports."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    InterviewAnswer,
    InterviewQuestion,
    InterviewReport,
    InterviewSession,
    ResumeProfile,
    SessionStatus,
)


class InterviewRepository:
    """Encapsulates all SQLAlchemy persistence operations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Sessions ---

    def create_session(
        self,
        *,
        candidate_name: str,
        target_role: str,
        role_description: str | None,
        session_token_hash: str,
        retention_days: int,
        default_max_followups: int,
    ) -> InterviewSession:
        expires_at = datetime.now(timezone.utc) + timedelta(days=retention_days)
        session = InterviewSession(
            candidate_name=candidate_name,
            target_role=target_role,
            role_description=role_description,
            session_token_hash=session_token_hash,
            status=SessionStatus.CREATED,
            max_followups=default_max_followups,
            expires_at=expires_at,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session(self, session_id: str) -> InterviewSession | None:
        stmt = select(InterviewSession).where(InterviewSession.id == session_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def save_session(self, session: InterviewSession) -> InterviewSession:
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def delete_session(self, session: InterviewSession) -> None:
        self.db.delete(session)
        self.db.commit()

    # --- Resume Profile ---

    def upsert_resume_profile(
        self,
        *,
        session_id: str,
        original_filename: str,
        extracted_text: str,
        structured_profile: dict[str, Any],
    ) -> ResumeProfile:
        existing = self.get_resume_profile(session_id)
        if existing:
            existing.original_filename = original_filename
            existing.extracted_text = extracted_text
            existing.structured_profile = structured_profile
            existing.updated_at = datetime.now(timezone.utc)
            self.db.add(existing)
            self.db.commit()
            self.db.refresh(existing)
            return existing

        profile = ResumeProfile(
            session_id=session_id,
            original_filename=original_filename,
            extracted_text=extracted_text,
            structured_profile=structured_profile,
        )
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def get_resume_profile(self, session_id: str) -> ResumeProfile | None:
        stmt = select(ResumeProfile).where(ResumeProfile.session_id == session_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def save_resume_profile(self, profile: ResumeProfile) -> ResumeProfile:
        profile.updated_at = datetime.now(timezone.utc)
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    # --- Questions ---

    def replace_questions(
        self,
        *,
        session_id: str,
        questions_data: list[dict[str, Any]],
    ) -> list[InterviewQuestion]:
        existing = self.list_questions(session_id)
        for q in existing:
            self.db.delete(q)
        self.db.flush()

        created: list[InterviewQuestion] = []
        for idx, item in enumerate(questions_data, start=1):
            question = InterviewQuestion(
                session_id=session_id,
                sequence_number=idx,
                category=item["category"],
                question_text=item["question_text"],
                difficulty=item.get("difficulty", "medium"),
                is_followup=item.get("is_followup", False),
                parent_question_id=item.get("parent_question_id"),
                evaluation_criteria=item.get("evaluation_criteria", []),
            )
            self.db.add(question)
            created.append(question)
        self.db.commit()
        for q in created:
            self.db.refresh(q)
        return created

    def insert_followup_question(
        self,
        *,
        session_id: str,
        after_sequence_number: int,
        parent_question_id: str,
        question_text: str,
        difficulty: str,
        evaluation_criteria: list[str],
    ) -> InterviewQuestion:
        questions = self.list_questions(session_id)
        for q in questions:
            if q.sequence_number > after_sequence_number:
                q.sequence_number += 1
                self.db.add(q)
        self.db.flush()

        followup = InterviewQuestion(
            session_id=session_id,
            sequence_number=after_sequence_number + 1,
            category="follow_up",
            question_text=question_text,
            difficulty=difficulty,
            is_followup=True,
            parent_question_id=parent_question_id,
            evaluation_criteria=evaluation_criteria,
        )
        self.db.add(followup)
        self.db.commit()
        self.db.refresh(followup)
        return followup

    def list_questions(self, session_id: str) -> list[InterviewQuestion]:
        stmt = (
            select(InterviewQuestion)
            .where(InterviewQuestion.session_id == session_id)
            .order_by(InterviewQuestion.sequence_number.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_question(self, session_id: str, question_id: str) -> InterviewQuestion | None:
        stmt = select(InterviewQuestion).where(
            InterviewQuestion.session_id == session_id,
            InterviewQuestion.id == question_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    # --- Answers ---

    def create_answer(
        self,
        *,
        session_id: str,
        question_id: str,
        answer_text: str,
        duration_seconds: int | None,
    ) -> InterviewAnswer:
        answer = InterviewAnswer(
            session_id=session_id,
            question_id=question_id,
            answer_text=answer_text,
            duration_seconds=duration_seconds,
        )
        self.db.add(answer)
        self.db.commit()
        self.db.refresh(answer)
        return answer

    def get_answer_by_question(self, question_id: str) -> InterviewAnswer | None:
        stmt = select(InterviewAnswer).where(InterviewAnswer.question_id == question_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_answers(self, session_id: str) -> list[InterviewAnswer]:
        stmt = (
            select(InterviewAnswer)
            .where(InterviewAnswer.session_id == session_id)
            .order_by(InterviewAnswer.submitted_at.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def save_answer_evaluation(
        self,
        answer: InterviewAnswer,
        evaluation: dict[str, Any],
    ) -> InterviewAnswer:
        answer.evaluation = evaluation
        self.db.add(answer)
        self.db.commit()
        self.db.refresh(answer)
        return answer

    # --- Reports ---

    def get_report(self, session_id: str) -> InterviewReport | None:
        stmt = select(InterviewReport).where(InterviewReport.session_id == session_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def upsert_report(
        self,
        *,
        session_id: str,
        overall_score: Decimal,
        score_label: str,
        category_scores: dict[str, float],
        dimension_scores: dict[str, float],
        strengths: list[str],
        improvements: list[str],
        question_feedback: list[dict[str, Any]],
        recommendations: list[str],
        preparation_plan: list[str],
        disclaimer: str,
    ) -> InterviewReport:
        existing = self.get_report(session_id)
        if existing:
            existing.overall_score = overall_score
            existing.score_label = score_label
            existing.category_scores = category_scores
            existing.dimension_scores = dimension_scores
            existing.strengths = strengths
            existing.improvements = improvements
            existing.question_feedback = question_feedback
            existing.recommendations = recommendations
            existing.preparation_plan = preparation_plan
            existing.disclaimer = disclaimer
            existing.generated_at = datetime.now(timezone.utc)
            self.db.add(existing)
            self.db.commit()
            self.db.refresh(existing)
            return existing

        report = InterviewReport(
            session_id=session_id,
            overall_score=overall_score,
            score_label=score_label,
            category_scores=category_scores,
            dimension_scores=dimension_scores,
            strengths=strengths,
            improvements=improvements,
            question_feedback=question_feedback,
            recommendations=recommendations,
            preparation_plan=preparation_plan,
            disclaimer=disclaimer,
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report
