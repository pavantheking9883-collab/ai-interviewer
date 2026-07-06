"""
AnswerScore Repository Interface

Domain repository contract for AnswerScore aggregate.
"""
from abc import abstractmethod
from uuid import UUID

from app.domain.entities.answer_score import AnswerScore
from app.domain.repositories.base_repository import IBaseRepository


class IAnswerScoreRepository(IBaseRepository[AnswerScore]):
    """Repository interface for AnswerScore aggregate."""
    
    @abstractmethod
    async def get_by_answer_id(self, answer_id: UUID) -> list[AnswerScore]:
        """
        Get all scores for an answer.
        
        Args:
            answer_id: Answer ID
            
        Returns:
            List of scores
        """
        pass
    
    @abstractmethod
    async def get_by_answer_and_category(
        self,
        answer_id: UUID,
        category: str
    ) -> AnswerScore | None:
        """
        Get score for an answer in a specific category.
        
        Args:
            answer_id: Answer ID
            category: Score category
            
        Returns:
            Score if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def delete_by_answer_id(self, answer_id: UUID) -> int:
        """
        Delete all scores for an answer.
        
        Args:
            answer_id: Answer ID
            
        Returns:
            Number of scores deleted
        """
        pass
