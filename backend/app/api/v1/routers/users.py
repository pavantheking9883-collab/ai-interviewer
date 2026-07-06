"""
Users Router.

Endpoints:
- GET /api/v1/users/profile - Get user profile
- PUT /api/v1/users/profile - Update user profile
- DELETE /api/v1/users/profile - Delete user account
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    CurrentUserDep,
    UserServiceDep,
)
from app.api.v1.schemas import (
    APIResponse,
    UpdateUserRequest,
    UserResponse,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/profile",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Get user profile",
    description="Get the authenticated user's profile",
    responses={
        200: {"description": "Profile retrieved successfully"},
        401: {"description": "Not authenticated"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_profile(
    current_user: CurrentUserDep,
    user_service: UserServiceDep,
) -> APIResponse[UserResponse]:
    """
    Get user profile.

    Returns the authenticated user's profile information.

    Returns:
    - User object with id, email, full_name, is_active, created_at
    """
    user_id = current_user.get("user_id")

    # Get profile from service
    user_profile = await user_service.get_profile(user_id)

    return APIResponse(
        success=True,
        message="Profile retrieved successfully",
        data=UserResponse(
            id=str(user_profile.id),
            email=user_profile.email,
            full_name=user_profile.full_name,
            is_active=user_profile.is_active,
            created_at=user_profile.created_at.isoformat(),
        ),
    )


@router.put(
    "/profile",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Update user profile",
    description="Update authenticated user's profile information",
    responses={
        200: {"description": "Profile updated successfully"},
        400: {"description": "Validation error or email already in use"},
        401: {"description": "Not authenticated"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def update_profile(
    current_user: CurrentUserDep,
    request: UpdateUserRequest,
    user_service: UserServiceDep,
) -> APIResponse[UserResponse]:
    """
    Update user profile.

    Request body:
    - full_name: (optional) New full name
    - email: (optional) New email address

    At least one field must be provided.

    Returns:
    - Updated user object
    """
    user_id = current_user.get("user_id")

    # Update profile in service
    updated_user = await user_service.update_profile(user_id, request)

    return APIResponse(
        success=True,
        message="Profile updated successfully",
        data=UserResponse(
            id=str(updated_user.id),
            email=updated_user.email,
            full_name=updated_user.full_name,
            is_active=updated_user.is_active,
            created_at=updated_user.created_at.isoformat(),
        ),
    )


@router.delete(
    "/profile",
    response_model=APIResponse[None],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete user account",
    description="Delete (soft-delete) the authenticated user's account",
    responses={
        204: {"description": "Account deleted successfully"},
        400: {"description": "Cannot delete account (e.g., active interview)"},
        401: {"description": "Not authenticated"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def delete_account(
    current_user: CurrentUserDep,
    user_service: UserServiceDep,
) -> None:
    """
    Delete user account.

    Soft-deletes the authenticated user's account. User cannot have
    any active interviews in progress.

    Returns:
    - 204 No Content on success
    """
    user_id = current_user.get("user_id")

    # Delete account in service
    await user_service.delete_account(user_id)

    return None
