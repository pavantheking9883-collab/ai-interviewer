"""
Unit of Work Pattern

Provides transaction management and repository access.
"""

from abc import ABC, abstractmethod
from typing import Any

from app.domain.repositories import (
    IAnswerRepository,
    IAnswerScoreRepository,
    IInterviewReportRepository,
    IInterviewSessionRepository,
    IQuestionRepository,
    IResumeRepository,
    IUserRepository,
)


class IUnitOfWork(ABC):
    """
    Unit of Work interface
    
    Manages transaction boundaries and provides access to repositories.
    All repository operations within a UoW share the same database transaction.
    """

    # Repository properties
    users: IUserRepository
    resumes: IResumeRepository
    interview_sessions: IInterviewSessionRepository
    questions: IQuestionRepository
    answers: IAnswerRepository
    answer_scores: IAnswerScoreRepository
    interview_reports: IInterviewReportRepository

    @abstractmethod
    async def __aenter__(self) -> "IUnitOfWork":
        """Enter async context manager - begin transaction"""
        pass

    @abstractmethod
    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit async context manager - commit or rollback"""
        pass

    @abstractmethod
    async def commit(self) -> None:
        """Commit the current transaction"""
        pass

    @abstractmethod
    async def rollback(self) -> None:
        """Rollback the current transaction"""
        pass

    @abstractmethod
    async def flush(self) -> None:
        """Flush pending changes to database without committing"""
        pass
