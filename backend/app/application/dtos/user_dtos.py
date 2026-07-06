"""
User Profile DTOs
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.application.dtos.common import BaseResponse


class UserProfileResponse(BaseResponse):
    """User profile response"""

    email: str = Field(..., description="User email address")
    full_name: str = Field(..., description="User full name")
    role: str = Field(..., description="User role (candidate/admin)")
    is_active: bool = Field(..., description="Account active status")
    is_verified: bool = Field(..., description="Email verification status")
    last_login_at: Optional[datetime] = Field(
        None, description="Last login timestamp"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={UUID: str},
    )


class UpdateProfileRequest(BaseModel):
    """Update user profile request"""

    full_name: Optional[str] = Field(
        None, min_length=2, max_length=100, description="User full name"
    )
    email: Optional[EmailStr] = Field(None, description="User email address")

    model_config = ConfigDict(frozen=True)


class DeactivateAccountRequest(BaseModel):
    """Account deactivation request"""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for deactivation"
    )

    model_config = ConfigDict(frozen=True)


class UserListResponse(BaseModel):
    """User list response (admin only)"""

    users: list[UserProfileResponse] = Field(..., description="List of users")
    total: int = Field(..., ge=0, description="Total number of users")

    model_config = ConfigDict(frozen=True)
