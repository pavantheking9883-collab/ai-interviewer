"""
InterviewReport Repository Interface

Domain repository contract for InterviewReport aggregate.
"""
from abc import abstractmethod
from uuid import UUID

from app.domain.entities.interview_report import InterviewReport
from app.domain.repositories.base_repository import IBaseRepository


class IInterviewReportRepository(IBaseRepository[InterviewReport]):
    """Repository interface for InterviewReport aggregate."""
    
    @abstractmethod
    async def get_by_session_id(self, session_id: UUID) -> InterviewReport | None:
        """
        Get report for an interview session.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            Report if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> list[InterviewReport]:
        """
        Get all reports for a user (via session relationship).
        
        Args:
            user_id: User ID
            skip: Number of reports to skip
            limit: Maximum number of reports to return
            
        Returns:
            List of user's reports
        """
        pass
    
    @abstractmethod
    async def exists_for_session(self, session_id: UUID) -> bool:
        """
        Check if report exists for a session.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            True if report exists, False otherwise
        """
        pass
    
    @abstractmethod
    async def delete_by_session_id(self, session_id: UUID) -> bool:
        """
        Delete report for a session.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            True if deleted, False if not found
        """
        pass
