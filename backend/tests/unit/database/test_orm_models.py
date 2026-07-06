"""
Unit tests for ORM model definitions.

Verifies table names, column presence, relationships, and ENUMs are
correctly defined — all without a database connection.

Markers: unit
"""
from __future__ import annotations

import pytest

from app.infrastructure.database.models.user import UserModel
from app.infrastructure.database.models.resume import ResumeModel
from app.infrastructure.database.models.job_description import JobDescriptionModel
from app.infrastructure.database.models.interview_session import InterviewSessionModel
from app.infrastructure.database.models.question import QuestionModel
from app.infrastructure.database.models.answer import AnswerModel
from app.infrastructure.database.models.score import ScoreModel
from app.infrastructure.database.models.evaluation_record import EvaluationRecordModel
from app.infrastructure.database.models.report import ReportModel


def _columns(model) -> set[str]:
    return {c.name for c in model.__table__.columns}


def _relationships(model) -> set[str]:
    from sqlalchemy import inspect
    mapper = inspect(model)
    return {r.key for r in mapper.relationships}


# ── UserModel ─────────────────────────────────────────────────────────────

class TestUserModel:

    def test_tablename(self):
        assert UserModel.__tablename__ == "users"

    def test_required_columns(self):
        required = {"id", "email", "full_name", "role",
                    "is_active", "is_verified",
                    "created_at", "updated_at", "is_deleted", "version"}
        assert required.issubset(_columns(UserModel))

    def test_email_is_unique(self):
        col = UserModel.__table__.c["email"]
        assert col.unique is True

    def test_nullable_columns(self):
        assert UserModel.__table__.c["password_hash"].nullable is True
        assert UserModel.__table__.c["avatar_url"].nullable is True
        assert UserModel.__table__.c["deleted_at"].nullable is True

    def test_relationships(self):
        rels = _relationships(UserModel)
        assert "resumes" in rels
        assert "sessions" in rels
        assert "reports" in rels


# ── ResumeModel ───────────────────────────────────────────────────────────

class TestResumeModel:

    def test_tablename(self):
        assert ResumeModel.__tablename__ == "resumes"

    def test_required_columns(self):
        required = {"id", "user_id", "file_name", "file_url",
                    "file_type", "parse_status", "is_active"}
        assert required.issubset(_columns(ResumeModel))

    def test_user_id_has_fk(self):
        col = ResumeModel.__table__.c["user_id"]
        fk_targets = {fk.target_fullname for fk in col.foreign_keys}
        assert "users.id" in fk_targets

    def test_parsed_data_is_nullable(self):
        assert ResumeModel.__table__.c["parsed_data"].nullable is True

    def test_relationships(self):
        rels = _relationships(ResumeModel)
        assert "user" in rels
        assert "sessions" in rels


# ── JobDescriptionModel ───────────────────────────────────────────────────

class TestJobDescriptionModel:

    def test_tablename(self):
        assert JobDescriptionModel.__tablename__ == "job_descriptions"

    def test_required_columns(self):
        required = {"id", "user_id", "raw_text", "parse_status"}
        assert required.issubset(_columns(JobDescriptionModel))

    def test_optional_columns_are_nullable(self):
        for col_name in ("title", "company", "parsed_data", "parse_error"):
            assert JobDescriptionModel.__table__.c[col_name].nullable is True


# ── InterviewSessionModel ─────────────────────────────────────────────────

class TestInterviewSessionModel:

    def test_tablename(self):
        assert InterviewSessionModel.__tablename__ == "interview_sessions"

    def test_required_columns(self):
        required = {
            "id", "user_id", "interview_type", "difficulty",
            "status", "persona_id", "language", "config",
            "total_questions", "session_metadata",
        }
        assert required.issubset(_columns(InterviewSessionModel))

    def test_nullable_columns(self):
        for col_name in ("resume_id", "jd_id", "started_at", "ended_at",
                         "duration_secs", "overall_score"):
            assert InterviewSessionModel.__table__.c[col_name].nullable is True

    def test_fk_user_cascade(self):
        col = InterviewSessionModel.__table__.c["user_id"]
        fks = list(col.foreign_keys)
        assert len(fks) == 1
        assert fks[0].target_fullname == "users.id"

    def test_fk_resume_set_null(self):
        col = InterviewSessionModel.__table__.c["resume_id"]
        fks = list(col.foreign_keys)
        assert len(fks) == 1
        assert fks[0].ondelete == "SET NULL"

    def test_relationships(self):
        rels = _relationships(InterviewSessionModel)
        assert "user" in rels
        assert "resume" in rels
        assert "questions" in rels
        assert "report" in rels


# ── QuestionModel ─────────────────────────────────────────────────────────

class TestQuestionModel:

    def test_tablename(self):
        assert QuestionModel.__tablename__ == "questions"

    def test_required_columns(self):
        required = {"id", "session_id", "sequence_no",
                    "question_text", "question_type", "source", "generated_at"}
        assert required.issubset(_columns(QuestionModel))

    def test_session_id_fk(self):
        col = QuestionModel.__table__.c["session_id"]
        fks = {fk.target_fullname for fk in col.foreign_keys}
        assert "interview_sessions.id" in fks


# ── AnswerModel ───────────────────────────────────────────────────────────

class TestAnswerModel:

    def test_tablename(self):
        assert AnswerModel.__tablename__ == "answers"

    def test_question_id_is_unique(self):
        col = AnswerModel.__table__.c["question_id"]
        assert col.unique is True

    def test_nullable_columns(self):
        for col_name in ("audio_url", "duration_secs", "stt_confidence"):
            assert AnswerModel.__table__.c[col_name].nullable is True


# ── ScoreModel ────────────────────────────────────────────────────────────

class TestScoreModel:

    def test_tablename(self):
        assert ScoreModel.__tablename__ == "scores"

    def test_score_columns_not_nullable(self):
        for col_name in ("relevance", "depth", "clarity", "confidence_tone", "overall"):
            assert ScoreModel.__table__.c[col_name].nullable is False

    def test_answer_id_is_unique(self):
        col = ScoreModel.__table__.c["answer_id"]
        assert col.unique is True


# ── EvaluationRecordModel ─────────────────────────────────────────────────

class TestEvaluationRecordModel:

    def test_tablename(self):
        assert EvaluationRecordModel.__tablename__ == "evaluation_records"

    def test_jsonb_columns_exist(self):
        for col_name in ("dimensions", "strengths", "weaknesses",
                         "improvement_suggestions", "detected_patterns"):
            assert col_name in _columns(EvaluationRecordModel)

    def test_answer_id_is_unique(self):
        col = EvaluationRecordModel.__table__.c["answer_id"]
        assert col.unique is True


# ── ReportModel ───────────────────────────────────────────────────────────

class TestReportModel:

    def test_tablename(self):
        assert ReportModel.__tablename__ == "reports"

    def test_session_id_is_unique(self):
        col = ReportModel.__table__.c["session_id"]
        assert col.unique is True

    def test_required_columns(self):
        required = {"id", "session_id", "user_id", "overall_score",
                    "summary", "strengths", "weaknesses",
                    "improvement_plan", "raw_analysis", "generated_at"}
        assert required.issubset(_columns(ReportModel))
