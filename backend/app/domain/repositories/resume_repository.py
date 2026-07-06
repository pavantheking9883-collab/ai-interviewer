"""
Resume Repository Interface

Domain repository contract for Resume aggregate.
"""
from abc import abstractmethod
from uuid import UUID

from app.domain.entities.resume import Resume
from app.domain.repositories.base_repository import IBaseRepository


class IResumeRepository(IBaseRepository[Resume]):
    """Repository interface for Resume aggregate."""
    
    @abstractmethod
    async def get_by_user_id(self, user_id: UUID, skip: int = 0, limit: int = 100) -> list[Resume]:
        """
        Get all resumes for a user.
        
        Args:
            user_id: User ID
            skip: Number of resumes to skip
            limit: Maximum number of resumes to return
            
        Returns:
            List of user's resumes
        """
        pass
    
    @abstractmethod
    async def get_latest_by_user_id(self, user_id: UUID) -> Resume | None:
        """
        Get user's most recent resume.
        
        Args:
            user_id: User ID
            
        Returns:
            Latest resume if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def delete_by_user_id(self, user_id: UUID) -> int:
        """
        Delete all resumes for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Number of resumes deleted
        """
        pass
