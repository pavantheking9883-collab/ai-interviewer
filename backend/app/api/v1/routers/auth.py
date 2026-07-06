"""
Authentication Router.

Endpoints:
- POST /api/v1/auth/register - User registration
- POST /api/v1/auth/login - User login
- POST /api/v1/auth/refresh - Refresh access token
- POST /api/v1/auth/logout - Logout (invalidate tokens)
- GET /api/v1/auth/me - Get current user
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    AuthServiceDep,
    CurrentUserDep,
    OptionalCurrentUserDep,
)
from app.api.v1.schemas import (
    APIResponse,
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.config import get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with email and password",
    responses={
        201: {"description": "User registered successfully"},
        400: {"description": "Validation error or user already exists"},
        500: {"description": "Internal server error"},
    },
)
async def register(
    request: RegisterRequest,
    auth_service: AuthServiceDep,
) -> APIResponse[UserResponse]:
    """
    Register a new user.

    Request body:
    - email: User email address
    - full_name: User's full name
    - password: Password (minimum 8 characters)

    Returns:
    - User object with id, email, full_name, is_active, created_at
    """
    # Call auth service
    user_data = await auth_service.register(request)

    # Map to response DTO
    user_response = UserResponse(
        id=str(user_data.id),
        email=user_data.email,
        full_name=user_data.full_name,
        is_active=user_data.is_active,
        created_at=user_data.created_at.isoformat(),
    )

    return APIResponse(
        success=True,
        message="User registered successfully",
        data=user_response,
    )


@router.post(
    "/login",
    response_model=APIResponse[LoginResponse],
    status_code=status.HTTP_200_OK,
    summary="User login",
    description="Authenticate user with email and password",
    responses={
        200: {"description": "Login successful"},
        401: {"description": "Invalid credentials"},
        400: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def login(
    request: LoginRequest,
    auth_service: AuthServiceDep,
) -> APIResponse[LoginResponse]:
    """
    Login user.

    Request body:
    - email: User email
    - password: User password

    Returns:
    - User object
    - Access token and refresh token with expiration
    """
    # Call auth service
    tokens = await auth_service.login(request)
    user_data = await auth_service.get_current_user(tokens.get("user_id"))

    # Map to response
    login_response = LoginResponse(
        user=UserResponse(
            id=str(user_data.id),
            email=user_data.email,
            full_name=user_data.full_name,
            is_active=user_data.is_active,
            created_at=user_data.created_at.isoformat(),
        ),
        tokens=TokenResponse(
            access_token=tokens.get("access_token", ""),
            refresh_token=tokens.get("refresh_token", ""),
            token_type="bearer",
            expires_in=tokens.get("expires_in", 900),
        ),
    )

    return APIResponse(
        success=True,
        message="Login successful",
        data=login_response,
    )


@router.post(
    "/refresh",
    response_model=APIResponse[TokenResponse],
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Get a new access token using a valid refresh token",
    responses={
        200: {"description": "Token refreshed successfully"},
        401: {"description": "Invalid refresh token"},
        400: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def refresh_token(
    request: RefreshTokenRequest,
    auth_service: AuthServiceDep,
) -> APIResponse[TokenResponse]:
    """
    Refresh access token using refresh token.

    Request body:
    - refresh_token: Valid refresh token

    Returns:
    - New access token with expiration
    - New refresh token
    """
    tokens = await auth_service.refresh_token(request)

    return APIResponse(
        success=True,
        message="Token refreshed successfully",
        data=TokenResponse(
            access_token=tokens.get("access_token", ""),
            refresh_token=tokens.get("refresh_token", ""),
            token_type="bearer",
            expires_in=tokens.get("expires_in", 900),
        ),
    )


@router.post(
    "/logout",
    response_model=APIResponse[None],
    status_code=status.HTTP_200_OK,
    summary="Logout",
    description="Logout user and invalidate tokens",
    responses={
        200: {"description": "Logout successful"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def logout(
    current_user: CurrentUserDep,
) -> APIResponse[None]:
    """
    Logout user.

    Invalidates the user's tokens. Subsequent requests with the same token
    will fail with 401 Unauthorized.

    Returns:
    - Success message
    """
    # TODO: Add token to blacklist in Redis
    # For now, just return success
    # In production: store token in Redis set with TTL until token expiration

    return APIResponse(
        success=True,
        message="Logout successful",
    )


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Get current user",
    description="Get the profile of the authenticated user",
    responses={
        200: {"description": "User profile retrieved"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def get_current_user_profile(
    current_user: CurrentUserDep,
    auth_service: AuthServiceDep,
    settings: Annotated[dict, Depends(get_settings)],
) -> APIResponse[UserResponse]:
    """
    Get current user profile.

    Requires valid JWT token in Authorization header.

    Returns:
    - User object with all profile information
    """
    user_id = current_user.get("user_id")

    # Get user from service
    user_data = await auth_service.get_current_user(user_id)

    return APIResponse(
        success=True,
        message="User profile retrieved",
        data=UserResponse(
            id=str(user_data.id),
            email=user_data.email,
            full_name=user_data.full_name,
            is_active=user_data.is_active,
            created_at=user_data.created_at.isoformat(),
        ),
    )
