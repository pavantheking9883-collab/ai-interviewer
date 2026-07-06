"""
Answer Repository Interface

Domain repository contract for Answer aggregate.
"""
from abc import abstractmethod
from uuid import UUID

from app.domain.entities.answer import Answer
from app.domain.repositories.base_repository import IBaseRepository


class IAnswerRepository(IBaseRepository[Answer]):
    """Repository interface for Answer aggregate."""
    
    @abstractmethod
    async def get_by_session_id(
        self,
        session_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> list[Answer]:
        """
        Get all answers for an interview session.
        
        Args:
            session_id: Interview session ID
            skip: Number of answers to skip
            limit: Maximum number of answers to return
            
        Returns:
            List of answers
        """
        pass
    
    @abstractmethod
    async def get_by_question_id(self, question_id: UUID) -> Answer | None:
        """
        Get answer for a specific question.
        
        Args:
            question_id: Question ID
            
        Returns:
            Answer if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def count_by_session(self, session_id: UUID) -> int:
        """
        Count answers in a session.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            Number of answers
        """
        pass
    
    @abstractmethod
    async def delete_by_session_id(self, session_id: UUID) -> int:
        """
        Delete all answers for a session.
        
        Args:
            session_id: Interview session ID
            
        Returns:
            Number of answers deleted
        """
        pass
