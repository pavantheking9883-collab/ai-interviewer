"""
Authentication Service Interface
"""

from abc import ABC, abstractmethod
from uuid import UUID

from app.application.dtos.auth_dtos import (
    AuthUserResponse,
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)


class IAuthService(ABC):
    """
    Authentication service interface
    
    Handles user authentication, registration, and token management.
    """

    @abstractmethod
    async def register(self, request: RegisterRequest) -> AuthUserResponse:
        """
        Register a new user
        
        Args:
            request: Registration request with email, password, and full name
            
        Returns:
            AuthUserResponse: Newly created user information
            
        Raises:
            EntityAlreadyExistsError: If email already exists
            ValidationError: If password or email validation fails
        """
        pass

    @abstractmethod
    async def login(self, request: LoginRequest) -> TokenResponse:
        """
        Authenticate user and generate tokens
        
        Args:
            request: Login request with email and password
            
        Returns:
            TokenResponse: Access token, refresh token, and user info
            
        Raises:
            EntityNotFoundError: If user not found
            ValidationError: If credentials are invalid
            BusinessRuleViolationError: If account is deactivated
        """
        pass

    @abstractmethod
    async def refresh_token(self, request: RefreshTokenRequest) -> TokenResponse:
        """
        Refresh access token using refresh token
        
        Args:
            request: Refresh token request
            
        Returns:
            TokenResponse: New access token and refresh token
            
        Raises:
            ValidationError: If refresh token is invalid or expired
        """
        pass

    @abstractmethod
    async def change_password(
        self, user_id: UUID, request: ChangePasswordRequest
    ) -> None:
        """
        Change user password
        
        Args:
            user_id: User ID
            request: Change password request with current and new password
            
        Raises:
            EntityNotFoundError: If user not found
            ValidationError: If current password is incorrect
        """
        pass

    @abstractmethod
    async def verify_email(self, token: str) -> AuthUserResponse:
        """
        Verify user email with verification token
        
        Args:
            token: Email verification token
            
        Returns:
            AuthUserResponse: Updated user information
            
        Raises:
            ValidationError: If token is invalid or expired
            EntityNotFoundError: If user not found
        """
        pass

    @abstractmethod
    async def forgot_password(self, email: str) -> None:
        """
        Initiate password reset process
        
        Args:
            email: User email address
            
        Note:
            Does not raise error if email not found (security best practice)
        """
        pass

    @abstractmethod
    async def reset_password(self, token: str, new_password: str) -> None:
        """
        Reset password using reset token
        
        Args:
            token: Password reset token
            new_password: New password
            
        Raises:
            ValidationError: If token is invalid or expired
            EntityNotFoundError: If user not found
        """
        pass

    @abstractmethod
    async def validate_token(self, token: str) -> UUID:
        """
        Validate JWT token and extract user ID
        
        Args:
            token: JWT access token
            
        Returns:
            UUID: User ID from token
            
        Raises:
            ValidationError: If token is invalid or expired
        """
        pass

    @abstractmethod
    async def get_current_user(self, user_id: UUID) -> AuthUserResponse:
        """
        Get current authenticated user information
        
        Args:
            user_id: User ID from token
            
        Returns:
            AuthUserResponse: Current user information
            
        Raises:
            EntityNotFoundError: If user not found
        """
        pass
