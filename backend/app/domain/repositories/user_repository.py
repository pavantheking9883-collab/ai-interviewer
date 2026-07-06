"""
User Repository Interface

Domain repository contract for User aggregate.
"""
from abc import abstractmethod
from uuid import UUID

from app.domain.entities.user import User
from app.domain.repositories.base_repository import IBaseRepository
from app.domain.value_objects import Email


class IUserRepository(IBaseRepository[User]):
    """Repository interface for User aggregate."""
    
    @abstractmethod
    async def get_by_email(self, email: Email) -> User | None:
        """
        Find user by email address.
        
        Args:
            email: Email value object
            
        Returns:
            User if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def exists_by_email(self, email: Email) -> bool:
        """
        Check if user with email exists.
        
        Args:
            email: Email value object
            
        Returns:
            True if exists, False otherwise
        """
        pass
    
    @abstractmethod
    async def get_active_users(self, skip: int = 0, limit: int = 100) -> list[User]:
        """
        Get all active users.
        
        Args:
            skip: Number of users to skip
            limit: Maximum number of users to return
            
        Returns:
            List of active users
        """
        pass
    
    @abstractmethod
    async def get_by_role(self, role: str, skip: int = 0, limit: int = 100) -> list[User]:
        """
        Get users by role.
        
        Args:
            role: User role (candidate, admin)
            skip: Number of users to skip
            limit: Maximum number of users to return
            
        Returns:
            List of users with specified role
        """
        pass
