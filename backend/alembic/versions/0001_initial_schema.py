"""Initial schema — all tables for Phase 2 database foundation.

Revision ID: 0001
Revises:
Create Date: 2026-07-05 00:00:00.000000

Creates tables:
    users
    resumes
    job_descriptions
    interview_sessions
    questions
    answers
    scores
    evaluation_records
    reports

Creates PostgreSQL ENUM types:
    user_role
    parse_status
    jd_parse_status
    session_status
    interview_type
    difficulty_level
    question_type
    question_source
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ── ENUM types ────────────────────────────────────────────────────────────────
# Defined here so upgrade/downgrade can create/drop them explicitly.

user_role = postgresql.ENUM(
    "user", "premium", "admin",
    name="user_role",
    create_type=False,
)
parse_status = postgresql.ENUM(
    "PENDING", "PARSING", "READY", "FAILED",
    name="parse_status",
    create_type=False,
)
jd_parse_status = postgresql.ENUM(
    "PENDING", "PARSING", "READY", "FAILED",
    name="jd_parse_status",
    create_type=False,
)
session_status = postgresql.ENUM(
    "PENDING", "ACTIVE", "PAUSED", "COMPLETING", "COMPLETED", "FAILED", "ABANDONED",
    name="session_status",
    create_type=False,
)
interview_type = postgresql.ENUM(
    "HR", "TECHNICAL", "BEHAVIORAL", "MIXED",
    name="interview_type",
    create_type=False,
)
difficulty_level = postgresql.ENUM(
    "EASY", "MEDIUM", "HARD", "ADAPTIVE",
    name="difficulty_level",
    create_type=False,
)
question_type = postgresql.ENUM(
    "OPENING", "TECHNICAL", "BEHAVIORAL", "FOLLOW_UP", "CLARIFICATION", "STRESS", "CLOSING",
    name="question_type",
    create_type=False,
)
question_source = postgresql.ENUM(
    "AI", "LIBRARY",
    name="question_source",
    create_type=False,
)


def upgrade() -> None:
    # ── Create ENUM types first ───────────────────────────────────────────
    user_role.create(op.get_bind(), checkfirst=True)
    parse_status.create(op.get_bind(), checkfirst=True)
    jd_parse_status.create(op.get_bind(), checkfirst=True)
    session_status.create(op.get_bind(), checkfirst=True)
    interview_type.create(op.get_bind(), checkfirst=True)
    difficulty_level.create(op.get_bind(), checkfirst=True)
    question_type.create(op.get_bind(), checkfirst=True)
    question_source.create(op.get_bind(), checkfirst=True)

    # ── users ──────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
            comment="Primary key — universally unique identifier.",
        ),
        sa.Column("email", sa.String(255), nullable=False,
                  comment="Lowercase email address — unique per user."),
        sa.Column("full_name", sa.String(255), nullable=False,
                  comment="Display name shown in the UI."),
        sa.Column("password_hash", sa.String(255), nullable=True,
                  comment="Argon2id hash of the user's password."),
        sa.Column(
            "role",
            user_role,
            server_default="user",
            nullable=False,
            comment="RBAC role: user | premium | admin.",
        ),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False,
                  comment="False when the account is suspended."),
        sa.Column("is_verified", sa.Boolean(), server_default="false", nullable=False,
                  comment="True after email verification."),
        sa.Column("avatar_url", sa.Text(), nullable=True,
                  comment="URL to the user's profile photo."),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=False,
                  comment="True when this row has been soft-deleted."),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True,
                  comment="UTC timestamp when soft-deleted."),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
            comment="UTC timestamp when this row was first created.",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
            comment="UTC timestamp when this row was last updated.",
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False,
                  comment="Optimistic locking counter."),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True,
                  comment="User ID who created this record."),
        sa.Column("updated_by_id", postgresql.UUID(as_uuid=True), nullable=True,
                  comment="User ID who last updated this record."),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
        comment="Platform user accounts and authentication credentials.",
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_is_deleted", "users", ["is_deleted"])
    op.create_index("ix_users_role", "users", ["role"])

    # ── resumes ────────────────────────────────────────────────────────────
    op.create_table(
        "resumes",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False,
                  comment="Owner of this resume."),
        sa.Column("file_name", sa.String(500), nullable=False),
        sa.Column("file_url", sa.Text(), nullable=False),
        sa.Column("file_type", sa.String(10), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("parsed_data", postgresql.JSONB(), nullable=True,
                  comment="Structured resume data."),
        sa.Column("parse_status", parse_status, server_default="PENDING", nullable=False),
        sa.Column("parse_error", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"],
                                name="fk_resumes_user_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_resumes"),
        comment="User-uploaded resumes and their parsed structured data.",
    )
    op.create_index("ix_resumes_user_id", "resumes", ["user_id"])
    op.create_index("ix_resumes_parse_status", "resumes", ["parse_status"])
    op.create_index("ix_resumes_is_deleted", "resumes", ["is_deleted"])

    # ── job_descriptions ───────────────────────────────────────────────────
    op.create_table(
        "job_descriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(500), nullable=True),
        sa.Column("company", sa.String(255), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("parsed_data", postgresql.JSONB(), nullable=True),
        sa.Column("parse_status", jd_parse_status, server_default="PENDING", nullable=False),
        sa.Column("parse_error", sa.Text(), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"],
                                name="fk_jd_user_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_job_descriptions"),
        comment="Job descriptions for use in interview sessions.",
    )
    op.create_index("ix_job_descriptions_user_id", "job_descriptions", ["user_id"])
    op.create_index("ix_job_descriptions_is_deleted", "job_descriptions", ["is_deleted"])

    # ── interview_sessions ─────────────────────────────────────────────────
    op.create_table(
        "interview_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("jd_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("interview_type", interview_type, nullable=False),
        sa.Column("difficulty", difficulty_level, nullable=False),
        sa.Column("persona_id", sa.String(100), server_default="default", nullable=False),
        sa.Column("language", sa.String(10), server_default="en", nullable=False),
        sa.Column("config", postgresql.JSONB(), server_default=sa.text("'{}'"), nullable=False),
        sa.Column("status", session_status, server_default="PENDING", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_secs", sa.Integer(), nullable=True),
        sa.Column("total_questions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("session_metadata", postgresql.JSONB(),
                  server_default=sa.text("'{}'"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"],
                                name="fk_sessions_user_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"],
                                name="fk_sessions_resume_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["jd_id"], ["job_descriptions.id"],
                                name="fk_sessions_jd_id", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_interview_sessions"),
        comment="Interview session lifecycle records.",
    )
    op.create_index("ix_sessions_user_id", "interview_sessions", ["user_id"])
    op.create_index("ix_sessions_status", "interview_sessions", ["status"])
    op.create_index("ix_sessions_interview_type", "interview_sessions", ["interview_type"])
    op.create_index("ix_sessions_is_deleted", "interview_sessions", ["is_deleted"])
    op.create_index("ix_sessions_resume_id", "interview_sessions", ["resume_id"])
    op.create_index("ix_sessions_jd_id", "interview_sessions", ["jd_id"])

    # ── questions ──────────────────────────────────────────────────────────
    op.create_table(
        "questions",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("question_type", question_type, nullable=False),
        sa.Column("topic", sa.String(255), nullable=True),
        sa.Column("source", question_source, server_default="AI", nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tts_audio_url", sa.Text(), nullable=True),
        sa.Column("tts_duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["interview_sessions.id"],
                                name="fk_questions_session_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_questions"),
        comment="Questions asked in interview sessions.",
    )
    op.create_index("ix_questions_session_id", "questions", ["session_id"])
    op.create_index("ix_questions_type", "questions", ["question_type"])

    # ── answers ────────────────────────────────────────────────────────────
    op.create_table(
        "answers",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transcript_text", sa.Text(), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("audio_url", sa.Text(), nullable=True),
        sa.Column("duration_secs", sa.Float(), nullable=True),
        sa.Column("stt_confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"],
                                name="fk_answers_question_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["interview_sessions.id"],
                                name="fk_answers_session_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_answers"),
        sa.UniqueConstraint("question_id", name="uq_answers_question_id"),
        comment="Candidate spoken answers (STT transcriptions).",
    )
    op.create_index("ix_answers_question_id", "answers", ["question_id"])
    op.create_index("ix_answers_session_id", "answers", ["session_id"])

    # ── scores ─────────────────────────────────────────────────────────────
    op.create_table(
        "scores",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("answer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relevance", sa.Float(), nullable=False),
        sa.Column("depth", sa.Float(), nullable=False),
        sa.Column("clarity", sa.Float(), nullable=False),
        sa.Column("confidence_tone", sa.Float(), nullable=False),
        sa.Column("overall", sa.Float(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["answer_id"], ["answers.id"],
                                name="fk_scores_answer_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["interview_sessions.id"],
                                name="fk_scores_session_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_scores"),
        sa.UniqueConstraint("answer_id", name="uq_scores_answer_id"),
        comment="Per-answer 4-dimension scores.",
    )
    op.create_index("ix_scores_answer_id", "scores", ["answer_id"])
    op.create_index("ix_scores_session_id", "scores", ["session_id"])

    # ── evaluation_records ─────────────────────────────────────────────────
    op.create_table(
        "evaluation_records",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("answer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("dimensions", postgresql.JSONB(),
                  server_default=sa.text("'{}'"), nullable=False),
        sa.Column("strengths", postgresql.JSONB(),
                  server_default=sa.text("'[]'"), nullable=False),
        sa.Column("weaknesses", postgresql.JSONB(),
                  server_default=sa.text("'[]'"), nullable=False),
        sa.Column("improvement_suggestions", postgresql.JSONB(),
                  server_default=sa.text("'[]'"), nullable=False),
        sa.Column("detected_patterns", postgresql.JSONB(),
                  server_default=sa.text("'[]'"), nullable=False),
        sa.Column("evaluated_by", sa.String(100), nullable=False),
        sa.Column("raw_llm_response", sa.Text(), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["answer_id"], ["answers.id"],
                                name="fk_eval_answer_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["interview_sessions.id"],
                                name="fk_eval_session_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_evaluation_records"),
        sa.UniqueConstraint("answer_id", name="uq_eval_answer_id"),
        comment="Rich multi-dimensional LLM evaluations.",
    )
    op.create_index("ix_eval_answer_id", "evaluation_records", ["answer_id"])
    op.create_index("ix_eval_session_id", "evaluation_records", ["session_id"])

    # ── reports ────────────────────────────────────────────────────────────
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True),
                  server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("strengths", postgresql.JSONB(),
                  server_default=sa.text("'[]'"), nullable=False),
        sa.Column("weaknesses", postgresql.JSONB(),
                  server_default=sa.text("'[]'"), nullable=False),
        sa.Column("improvement_plan", postgresql.JSONB(),
                  server_default=sa.text("'[]'"), nullable=False),
        sa.Column("raw_analysis", postgresql.JSONB(),
                  server_default=sa.text("'{}'"), nullable=False),
        sa.Column("pdf_url", sa.Text(), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["interview_sessions.id"],
                                name="fk_reports_session_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"],
                                name="fk_reports_user_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_reports"),
        sa.UniqueConstraint("session_id", name="uq_reports_session_id"),
        comment="Post-interview reports generated by the FeedbackEngine.",
    )
    op.create_index("ix_reports_session_id", "reports", ["session_id"])
    op.create_index("ix_reports_user_id", "reports", ["user_id"])


def downgrade() -> None:
    # Drop in reverse FK dependency order
    op.drop_table("reports")
    op.drop_table("evaluation_records")
    op.drop_table("scores")
    op.drop_table("answers")
    op.drop_table("questions")
    op.drop_table("interview_sessions")
    op.drop_table("job_descriptions")
    op.drop_table("resumes")
    op.drop_table("users")

    # Drop ENUM types
    question_source.drop(op.get_bind(), checkfirst=True)
    question_type.drop(op.get_bind(), checkfirst=True)
    difficulty_level.drop(op.get_bind(), checkfirst=True)
    interview_type.drop(op.get_bind(), checkfirst=True)
    session_status.drop(op.get_bind(), checkfirst=True)
    jd_parse_status.drop(op.get_bind(), checkfirst=True)
    parse_status.drop(op.get_bind(), checkfirst=True)
    user_role.drop(op.get_bind(), checkfirst=True)
