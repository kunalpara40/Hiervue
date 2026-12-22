"""Initial InterviewAI schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-22
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "interview_sessions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("candidate_name", sa.String(length=120), nullable=False),
        sa.Column("target_role", sa.String(length=160), nullable=False),
        sa.Column("role_description", sa.Text(), nullable=True),
        sa.Column(
            "mode",
            sa.Enum("TEXT", "VIDEO", name="interview_mode", native_enum=False),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "CREATED",
                "RESUME_UPLOADED",
                "READY",
                "ACTIVE",
                "COMPLETED",
                "FAILED",
                name="session_status",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("session_token_hash", sa.String(length=64), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("current_question_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_followups", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("followups_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("conversation_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("video_consent_given", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("video_session_id", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_interview_sessions_session_token_hash", "interview_sessions", ["session_token_hash"])

    op.create_table(
        "resume_profiles",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=36),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("structured_profile", sa.JSON(), nullable=False),
        sa.Column("original_filename", sa.String(length=160), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_resume_profiles_session_id", "resume_profiles", ["session_id"])

    op.create_table(
        "interview_questions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=36),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("is_followup", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("parent_question_id", sa.String(length=36), nullable=True),
        sa.Column("evaluation_criteria", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interview_questions_session_id", "interview_questions", ["session_id"])

    op.create_table(
        "interview_answers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=36),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "question_id",
            sa.String(length=36),
            sa.ForeignKey("interview_questions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("answer_text", sa.Text(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("evaluation", sa.JSON(), nullable=True),
    )
    op.create_index("ix_interview_answers_session_id", "interview_answers", ["session_id"])
    op.create_index("ix_interview_answers_question_id", "interview_answers", ["question_id"])

    op.create_table(
        "interview_reports",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=36),
            sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("overall_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("score_label", sa.String(length=40), nullable=False),
        sa.Column("category_scores", sa.JSON(), nullable=False),
        sa.Column("dimension_scores", sa.JSON(), nullable=False),
        sa.Column("strengths", sa.JSON(), nullable=False),
        sa.Column("improvements", sa.JSON(), nullable=False),
        sa.Column("question_feedback", sa.JSON(), nullable=False),
        sa.Column("recommendations", sa.JSON(), nullable=False),
        sa.Column("preparation_plan", sa.JSON(), nullable=False),
        sa.Column("disclaimer", sa.Text(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interview_reports_session_id", "interview_reports", ["session_id"])


def downgrade() -> None:
    op.drop_table("interview_reports")
    op.drop_table("interview_answers")
    op.drop_table("interview_questions")
    op.drop_table("resume_profiles")
    op.drop_table("interview_sessions")
