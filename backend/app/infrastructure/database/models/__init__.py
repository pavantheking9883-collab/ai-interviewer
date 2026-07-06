"""
ORM Models package.

Importing this package registers all models with the SQLAlchemy mapper
registry, which is required for:
  - Alembic autogenerate to detect all tables.
  - Relationship resolution across models.

Import order matters: models with foreign keys must be imported after the
tables they reference. The ordering below satisfies all FK dependencies.
"""

# Core user model (no FK dependencies)
from app.infrastructure.database.models.user import UserModel

# Resume depends on users
from app.infrastructure.database.models.resume import ResumeModel

# Job description depends on users
from app.infrastructure.database.models.job_description import JobDescriptionModel

# Session depends on users, resumes, job_descriptions
from app.infrastructure.database.models.interview_session import InterviewSessionModel

# Question depends on interview_sessions
from app.infrastructure.database.models.question import QuestionModel

# Answer depends on questions and interview_sessions
from app.infrastructure.database.models.answer import AnswerModel

# Score depends on answers and interview_sessions
from app.infrastructure.database.models.score import ScoreModel

# EvaluationRecord depends on answers and interview_sessions
from app.infrastructure.database.models.evaluation_record import EvaluationRecordModel

# Report depends on interview_sessions and users
from app.infrastructure.database.models.report import ReportModel

__all__ = [
    "UserModel",
    "ResumeModel",
    "JobDescriptionModel",
    "InterviewSessionModel",
    "QuestionModel",
    "AnswerModel",
    "ScoreModel",
    "EvaluationRecordModel",
    "ReportModel",
]
