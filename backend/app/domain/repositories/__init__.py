"""
Domain Repository Interfaces

Repository contracts defined in the domain layer.
Infrastructure layer implements these interfaces.

Following Dependency Inversion Principle:
- Domain defines the contract (interface)
- Infrastructure implements the contract
- Domain doesn't depend on infrastructure
"""
from app.domain.repositories.user_repository import IUserRepository
from app.domain.repositories.resume_repository import IResumeRepository
from app.domain.repositories.interview_session_repository import IInterviewSessionRepository
from app.domain.repositories.question_repository import IQuestionRepository
from app.domain.repositories.answer_repository import IAnswerRepository
from app.domain.repositories.answer_score_repository import IAnswerScoreRepository
from app.domain.repositories.interview_report_repository import IInterviewReportRepository

__all__ = [
    "IUserRepository",
    "IResumeRepository",
    "IInterviewSessionRepository",
    "IQuestionRepository",
    "IAnswerRepository",
    "IAnswerScoreRepository",
    "IInterviewReportRepository",
]
