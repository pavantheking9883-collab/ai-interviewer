"""
Repository infrastructure package.

Public surface:
  - BaseRepository — generic async CRUD + soft-delete + pagination
  - UnitOfWork — transaction scope manager
  - Domain repository implementations (UserRepository, ResumeRepository, etc.)
"""
from app.infrastructure.database.repositories.base import BaseRepository
from app.infrastructure.database.repositories.uow import UnitOfWork, get_unit_of_work

# Domain repository implementations
from app.infrastructure.database.repositories.domain_user_repository import UserRepository
from app.infrastructure.database.repositories.domain_resume_repository import ResumeRepository
from app.infrastructure.database.repositories.domain_interview_session_repository import InterviewSessionRepository
from app.infrastructure.database.repositories.domain_question_repository import QuestionRepository
from app.infrastructure.database.repositories.domain_answer_repository import AnswerRepository
from app.infrastructure.database.repositories.domain_answer_score_repository import AnswerScoreRepository
from app.infrastructure.database.repositories.domain_interview_report_repository import InterviewReportRepository

__all__ = [
    "BaseRepository",
    "UnitOfWork",
    "get_unit_of_work",
    # Domain implementations
    "UserRepository",
    "ResumeRepository",
    "InterviewSessionRepository",
    "QuestionRepository",
    "AnswerRepository",
    "AnswerScoreRepository",
    "InterviewReportRepository",
]
