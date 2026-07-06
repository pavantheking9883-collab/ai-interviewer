"""
SQLAlchemy Unit of Work Implementation
"""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.common.unit_of_work import IUnitOfWork
from app.infrastructure.database.repositories import (
    DomainAnswerRepository,
    DomainAnswerScoreRepository,
    DomainInterviewReportRepository,
    DomainInterviewSessionRepository,
    DomainQuestionRepository,
    DomainResumeRepository,
    DomainUserRepository,
)


class SQLAlchemyUnitOfWork(IUnitOfWork):
    """
    SQLAlchemy implementation of Unit of Work
    
    Manages database transactions and provides access to repositories.
    All repositories share the same SQLAlchemy session within a transaction.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize Unit of Work with a database session
        
        Args:
            session: SQLAlchemy async session
        """
        self._session = session
        
        # Initialize repositories with shared session
        self.users = DomainUserRepository(session)
        self.resumes = DomainResumeRepository(session)
        self.interview_sessions = DomainInterviewSessionRepository(session)
        self.questions = DomainQuestionRepository(session)
        self.answers = DomainAnswerRepository(session)
        self.answer_scores = DomainAnswerScoreRepository(session)
        self.interview_reports = DomainInterviewReportRepository(session)

    async def __aenter__(self) -> "SQLAlchemyUnitOfWork":
        """Enter async context manager - begin transaction"""
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """
        Exit async context manager
        
        If an exception occurred, rollback the transaction.
        Otherwise, commit the transaction.
        """
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()

    async def commit(self) -> None:
        """Commit the current transaction"""
        await self._session.commit()

    async def rollback(self) -> None:
        """Rollback the current transaction"""
        await self._session.rollback()

    async def flush(self) -> None:
        """Flush pending changes to database without committing"""
        await self._session.flush()
