"""
InterviewSession Repository Interface

Domain repository contract for InterviewSession aggregate.
"""
from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from app.domain.entities.interview_session import InterviewSession
from app.domain.repositories.base_repository import IBaseRepository
from app.domain.value_objects import InterviewType, SessionStatus


class IInterviewSessionRepository(IBaseRepository[InterviewSession]):
    """Repository interface for InterviewSession aggregate."""
    
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> list[InterviewSession]:
        """
        Get all sessions for a user.
        
        Args:
            user_id: User ID
            skip: Number of sessions to skip
            limit: Maximum number of sessions to return
            
        Returns:
            List of user's sessions
        """
        pass
    
    @abstractmethod
    async def get_by_status(
        self,
        status: SessionStatus,
        skip: int = 0,
        limit: int = 100
    ) -> list[InterviewSession]:
        """
        Get sessions by status.
        
        Args:
            status: Session status
            skip: Number of sessions to skip
            limit: Maximum number of sessions to return
            
        Returns:
            List of sessions with specified status
        """
        pass
    
    @abstractmethod
    async def get_by_user_and_status(
        self,
        user_id: UUID,
        status: SessionStatus
    ) -> list[InterviewSession]:
        """
        Get user's sessions filtered by status.
        
        Args:
            user_id: User ID
            status: Session status
            
        Returns:
            List of matching sessions
        """
        pass
    
    @abstractmethod
    async def get_by_type(
        self,
        interview_type: InterviewType,
        skip: int = 0,
        limit: int = 100
    ) -> list[InterviewSession]:
        """
        Get sessions by interview type.
        
        Args:
            interview_type: Interview type
            skip: Number of sessions to skip
            limit: Maximum number of sessions to return
            
        Returns:
            List of sessions with specified type
        """
        pass
    
    @abstractmethod
    async def get_completed_after(
        self,
        after_date: datetime,
        skip: int = 0,
        limit: int = 100
    ) -> list[InterviewSession]:
        """
        Get completed sessions after a date.
        
        Args:
            after_date: Cutoff date
            skip: Number of sessions to skip
            limit: Maximum number of sessions to return
            
        Returns:
            List of completed sessions after date
        """
        pass
