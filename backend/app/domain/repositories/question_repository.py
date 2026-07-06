"""
Question Repository Interface

Domain repository contract for Question aggregate.
"""
from abc import abstractmethod
from uuid import UUID

from app.domain.entities.question import Question
from app.domain.repositories.base_repository import IBaseRepository


class IQuestionRepository(IBaseRepository[Question]):
    """Repository interface for Question aggregate."""
    
    @abstractmethod
    async def get_by_session_id(
        self,
        session_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> list[Question]:
        """
        Get all questions for an interview session.
        
        Args:
            session_id: Interview session ID
            skip: Number of questions to skip
            limit: Maximum number of questions to return
            
        Returns:
            List of questions ordered by sequence number
        """
        pass
    
    @abstractmethod
    async def get_by_session_ordered(self, session_id: UUID) -> list[Question]:
        """
        Get all questions for a session ordered by sequence number.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            List of questions in order
        """
        pass
    
    @abstractmethod
    async def count_by_session(self, session_id: UUID) -> int:
        """
        Count questions in a session.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            Number of questions
        """
        pass
    
    @abstractmethod
    async def delete_by_session_id(self, session_id: UUID) -> int:
        """
        Delete all questions for a session.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            Number of questions deleted
        """
        pass
