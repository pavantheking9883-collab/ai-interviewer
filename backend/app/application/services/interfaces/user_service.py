"""
User Profile Service Interface
"""

from abc import ABC, abstractmethod
from uuid import UUID

from app.application.dtos.common import PaginationRequest
from app.application.dtos.user_dtos import (
    UpdateProfileRequest,
    UserListResponse,
    UserProfileResponse,
)


class IUserService(ABC):
    """
    User profile service interface
    
    Handles user profile management operations.
    """

    @abstractmethod
    async def get_profile(self, user_id: UUID) -> UserProfileResponse:
        """
        Get user profile by ID
        
        Args:
            user_id: User ID
            
        Returns:
            UserProfileResponse: User profile information
            
        Raises:
            EntityNotFoundError: If user not found
        """
        pass

    @abstractmethod
    async def update_profile(
        self, user_id: UUID, request: UpdateProfileRequest
    ) -> UserProfileResponse:
        """
        Update user profile
        
        Args:
            user_id: User ID
            request: Update profile request with new data
            
        Returns:
            UserProfileResponse: Updated user profile
            
        Raises:
            EntityNotFoundError: If user not found
            EntityAlreadyExistsError: If new email already exists
            ValidationError: If validation fails
        """
        pass

    @abstractmethod
    async def deactivate_account(self, user_id: UUID, reason: str | None = None) -> None:
        """
        Deactivate user account
        
        Args:
            user_id: User ID
            reason: Optional deactivation reason
            
        Raises:
            EntityNotFoundError: If user not found
            BusinessRuleViolationError: If user has active interviews
        """
        pass

    @abstractmethod
    async def activate_account(self, user_id: UUID) -> UserProfileResponse:
        """
        Activate user account
        
        Args:
            user_id: User ID
            
        Returns:
            UserProfileResponse: Updated user profile
            
        Raises:
            EntityNotFoundError: If user not found
        """
        pass

    @abstractmethod
    async def delete_account(self, user_id: UUID) -> None:
        """
        Soft delete user account
        
        Args:
            user_id: User ID
            
        Raises:
            EntityNotFoundError: If user not found
            BusinessRuleViolationError: If user has active interviews
        """
        pass

    @abstractmethod
    async def list_users(
        self, pagination: PaginationRequest, role_filter: str | None = None
    ) -> UserListResponse:
        """
        List all users (admin only)
        
        Args:
            pagination: Pagination parameters
            role_filter: Optional role filter (candidate/admin)
            
        Returns:
            UserListResponse: List of users with pagination
        """
        pass

    @abstractmethod
    async def get_user_by_email(self, email: str) -> UserProfileResponse:
        """
        Get user by email address
        
        Args:
            email: User email address
            
        Returns:
            UserProfileResponse: User profile information
            
        Raises:
            EntityNotFoundError: If user not found
        """
        pass
