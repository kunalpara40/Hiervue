"""Shared pytest fixtures for isolated DB, mocked Groq, and TestClient."""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

# Ensure tests use an isolated secret and settings
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only-do-not-use-in-prod")
os.environ.setdefault("ENVIRONMENT", "test")

from app.api.dependencies import get_groq_service, rate_limiter
from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import create_app
from app.schemas.evaluation import (
    AnswerEvaluationLLMOutput,
    DimensionScoresRaw,
    FinalSummaryLLMOutput,
)
from app.schemas.interview import (
    FollowupDecisionLLMOutput,
    GeneratedQuestionItem,
    InterviewPlanLLMOutput,
)
from app.schemas.resume import (
    EducationItem,
    ExperienceItem,
    ProjectItem,
    StructuredResumeProfile,
)


class FakeGroqService:
    """Deterministic fake Groq service for automated CI tests (PRD Section 15.2)."""

    def __init__(self, *, ask_followup_once: bool = False) -> None:
        self.ask_followup_once = ask_followup_once
        self.followup_triggered = False

    async def extract_resume_profile(
        self, *, session_id: str, target_role: str, resume_text: str
    ) -> StructuredResumeProfile:
        return StructuredResumeProfile(
            summary=f"Candidate targeting {target_role} with Python backend experience.",
            skills=["Python", "FastAPI", "SQL", "Testing"],
            experience=[
                ExperienceItem(
                    role="Backend Intern",
                    company="Acme Tech",
                    duration="6 months",
                    highlights=["Built REST APIs with FastAPI"],
                )
            ],
            projects=[
                ProjectItem(
                    name="Task API",
                    description="RESTful task tracker with SQLite and pytest.",
                    technologies=["Python", "FastAPI", "SQLite"],
                    highlights=["90% test coverage"],
                )
            ],
            education=[EducationItem(degree="B.Sc. Computer Science", institution="State Univ", year="2025")],
            certifications=["AWS Cloud Practitioner"],
            achievements=["Hackathon finalist"],
            tools_and_technologies=["Git", "Docker", "pytest"],
            areas_to_verify=["Depth of SQL indexing experience"],
        )

    async def generate_interview_plan(
        self,
        *,
        session_id: str,
        candidate_name: str,
        target_role: str,
        role_description: str | None,
        resume_profile: dict,
        num_questions: int,
        difficulty: str,
    ) -> InterviewPlanLLMOutput:
        base_questions = [
            GeneratedQuestionItem(
                category="introduction",
                question=f"Tell me about your background and interest in the {target_role} role.",
                difficulty=difficulty,  # type: ignore[arg-type]
                evaluation_criteria=["Clear summary", "Relevant motivation"],
            ),
            GeneratedQuestionItem(
                category="role_knowledge",
                question="How does FastAPI validate request payloads and handle dependency injection?",
                difficulty=difficulty,  # type: ignore[arg-type]
                evaluation_criteria=["Mentions Pydantic", "Explains Depends"],
            ),
            GeneratedQuestionItem(
                category="project_discussion",
                question="Walk me through the architecture of your Task API project.",
                difficulty=difficulty,  # type: ignore[arg-type]
                evaluation_criteria=["Architecture clarity", "Personal contribution"],
            ),
            GeneratedQuestionItem(
                category="problem_solving",
                question="How would you debug a slow SQL query in production?",
                difficulty=difficulty,  # type: ignore[arg-type]
                evaluation_criteria=["Mentions EXPLAIN/indexes", "Systematic approach"],
            ),
            GeneratedQuestionItem(
                category="behavioural",
                question="Tell me about a time you resolved a disagreement with a teammate.",
                difficulty=difficulty,  # type: ignore[arg-type]
                evaluation_criteria=["STAR structure", "Constructive outcome"],
            ),
            GeneratedQuestionItem(
                category="closing",
                question="Do you have any questions about the role or team?",
                difficulty="easy",
                evaluation_criteria=["Thoughtful engagement"],
            ),
        ]
        return InterviewPlanLLMOutput(questions=base_questions[:num_questions])

    async def decide_followup(
        self,
        *,
        session_id: str,
        target_role: str,
        current_question: str,
        evaluation_criteria: list[str],
        answer_text: str,
        conversation_summary: str,
        followups_remaining: int,
        is_current_followup: bool,
    ) -> FollowupDecisionLLMOutput:
        if self.ask_followup_once and not self.followup_triggered and followups_remaining > 0 and not is_current_followup:
            self.followup_triggered = True
            return FollowupDecisionLLMOutput(
                ask_followup=True,
                followup_question="Can you share a concrete metric from that project?",
                evaluation_criteria=["Provides specific measurable outcome"],
                updated_summary="Candidate answered intro; asking for concrete metric.",
                interviewer_acknowledgement="Great start! Let me follow up on one detail.",
            )
        return FollowupDecisionLLMOutput(
            ask_followup=False,
            followup_question=None,
            updated_summary="Interview progressing smoothly.",
            interviewer_acknowledgement="Thank you, that was clear. Let's move on.",
        )

    async def evaluate_answer(
        self,
        *,
        session_id: str,
        target_role: str,
        category: str,
        question_text: str,
        evaluation_criteria: list[str],
        answer_text: str,
    ) -> AnswerEvaluationLLMOutput:
        return AnswerEvaluationLLMOutput(
            scores=DimensionScoresRaw(
                relevance=4,
                role_knowledge=4,
                reasoning=3,
                clarity=4,
                evidence=3,
            ),
            strengths=["Addressed the prompt directly"],
            improvements=["Include more concrete performance metrics"],
            feedback="Solid answer demonstrating relevant foundation; deepen with concrete examples.",
        )

    async def generate_final_summary(
        self,
        *,
        session_id: str,
        target_role: str,
        overall_score: float,
        dimension_scores: dict[str, float],
        per_question_digest: list[dict],
    ) -> FinalSummaryLLMOutput:
        return FinalSummaryLLMOutput(
            strengths=["Clear communication and structured answers", "Good alignment with Python basics"],
            improvements=["Add measurable results to project stories", "Go deeper on database tuning"],
            recommendations=["SQL indexing & query plans", "STAR behavioural storytelling"],
            preparation_plan=[
                "Review EXPLAIN plans in SQLite/PostgreSQL.",
                "Write down 3 quantified project achievements.",
                "Run another mock interview at hard difficulty.",
            ],
        )


def make_test_settings(tmp_path: Path) -> Settings:
    return Settings(
        APP_NAME="InterviewAI-Test",
        ENVIRONMENT="test",
        SECRET_KEY="test-secret-key-for-pytest-only-do-not-use-in-prod",
        DATABASE_URL=f"sqlite:///{tmp_path / 'test.db'}",
        GROQ_API_KEY="gsk_test_fake",
        GROQ_MODEL="llama-test",
        UPLOAD_DIR=str(tmp_path / "uploads"),
        MAX_RESUME_SIZE_MB=1,
        DELETE_UPLOAD_AFTER_EXTRACTION=True,
        RATE_LIMIT_REQUESTS_PER_MINUTE=200,
    )


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    return make_test_settings(tmp_path)


@pytest.fixture()
def fake_groq() -> FakeGroqService:
    return FakeGroqService(ask_followup_once=True)


@pytest.fixture()
def client(test_settings: Settings, fake_groq: FakeGroqService) -> Generator[TestClient, None, None]:
    rate_limiter.reset()
    engine = create_engine(
        test_settings.database_url,
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_groq_service] = lambda: fake_groq

    with TestClient(app) as tc:
        yield tc

    app.dependency_overrides.clear()
    engine.dispose()
