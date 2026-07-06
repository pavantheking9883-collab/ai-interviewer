"""
API Response and Request Schemas.

Consistent request/response DTOs for all endpoints.
"""

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """
    Standard API response wrapper.

    All endpoints return this structure with:
    - success: boolean indicating request success
    - message: optional message for UI display
    - data: response payload (generic type)
    - errors: list of validation/business logic errors
    """

    success: bool = Field(..., description="Whether the request was successful")
    message: Optional[str] = Field(None, description="Optional message for UI")
    data: Optional[T] = Field(None, description="Response payload")
    errors: list[str] = Field(default_factory=list, description="List of error messages")

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Operation completed successfully",
                "data": {},
                "errors": [],
            }
        }


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response with metadata."""

    items: list[T] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")

    class Config:
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 0,
                "page": 1,
                "limit": 10,
                "pages": 0,
            }
        }


# =============================================================================
# Authentication Request/Response Models
# =============================================================================


class RegisterRequest(BaseModel):
    """User registration request."""

    email: str = Field(..., description="User email", example="user@example.com")
    full_name: str = Field(..., description="Full name", example="John Doe")
    password: str = Field(..., description="Password (min 8 chars)", example="SecurePass123!")

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john@example.com",
                "full_name": "John Doe",
                "password": "SecurePass123!",
            }
        }


class LoginRequest(BaseModel):
    """User login request."""

    email: str = Field(..., description="User email", example="user@example.com")
    password: str = Field(..., description="Password", example="SecurePass123!")

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john@example.com",
                "password": "SecurePass123!",
            }
        }


class RefreshTokenRequest(BaseModel):
    """Token refresh request."""

    refresh_token: str = Field(..., description="Refresh token")


class TokenResponse(BaseModel):
    """Token response."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiration in seconds")

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJ...",
                "refresh_token": "eyJ...",
                "token_type": "bearer",
                "expires_in": 900,
            }
        }


class UserResponse(BaseModel):
    """User response."""

    id: str = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    full_name: str = Field(..., description="Full name")
    is_active: bool = Field(..., description="Whether user is active")
    created_at: str = Field(..., description="Creation timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "uuid",
                "email": "john@example.com",
                "full_name": "John Doe",
                "is_active": True,
                "created_at": "2026-07-06T12:00:00Z",
            }
        }


class LoginResponse(BaseModel):
    """Login response with user and tokens."""

    user: UserResponse = Field(..., description="User information")
    tokens: TokenResponse = Field(..., description="Authentication tokens")

    class Config:
        json_schema_extra = {
            "example": {
                "user": {
                    "id": "uuid",
                    "email": "john@example.com",
                    "full_name": "John Doe",
                    "is_active": True,
                    "created_at": "2026-07-06T12:00:00Z",
                },
                "tokens": {
                    "access_token": "eyJ...",
                    "refresh_token": "eyJ...",
                    "token_type": "bearer",
                    "expires_in": 900,
                },
            }
        }


# =============================================================================
# User Request/Response Models
# =============================================================================


class UpdateUserRequest(BaseModel):
    """Update user profile request."""

    full_name: Optional[str] = Field(None, description="Full name")
    email: Optional[str] = Field(None, description="Email address")

    class Config:
        json_schema_extra = {
            "example": {
                "full_name": "Jane Doe",
                "email": "jane@example.com",
            }
        }


# =============================================================================
# Resume Request/Response Models
# =============================================================================


class ResumeResponse(BaseModel):
    """Resume response."""

    id: str = Field(..., description="Resume ID")
    user_id: str = Field(..., description="User ID")
    file_name: str = Field(..., description="File name")
    file_size: int = Field(..., description="File size in bytes")
    content_type: str = Field(..., description="MIME type")
    parsed_data: Optional[dict] = Field(None, description="Parsed resume data")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "uuid",
                "user_id": "uuid",
                "file_name": "resume.pdf",
                "file_size": 102400,
                "content_type": "application/pdf",
                "parsed_data": None,
                "created_at": "2026-07-06T12:00:00Z",
                "updated_at": "2026-07-06T12:00:00Z",
            }
        }


class UpdateResumeRequest(BaseModel):
    """Update resume request."""

    file_name: Optional[str] = Field(None, description="File name")


# =============================================================================
# Interview Request/Response Models
# =============================================================================


class CreateInterviewRequest(BaseModel):
    """Create interview request."""

    title: str = Field(..., description="Interview title")
    interview_type: str = Field(
        ..., description="Type: technical, behavioral, hr"
    )
    difficulty: Optional[str] = Field(None, description="Difficulty: easy, medium, hard")
    job_description: Optional[str] = Field(None, description="Job description")
    resume_id: Optional[str] = Field(None, description="Resume ID")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Python Backend Developer",
                "interview_type": "technical",
                "difficulty": "medium",
                "job_description": "Looking for a senior Python developer...",
                "resume_id": "uuid",
            }
        }


class InterviewResponse(BaseModel):
    """Interview response."""

    id: str = Field(..., description="Interview ID")
    user_id: str = Field(..., description="User ID")
    title: str = Field(..., description="Interview title")
    interview_type: str = Field(..., description="Interview type")
    difficulty: Optional[str] = Field(None, description="Difficulty level")
    status: str = Field(..., description="Status: draft, in_progress, completed")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "uuid",
                "user_id": "uuid",
                "title": "Python Backend Developer",
                "interview_type": "technical",
                "difficulty": "medium",
                "status": "draft",
                "created_at": "2026-07-06T12:00:00Z",
                "updated_at": "2026-07-06T12:00:00Z",
            }
        }


class InterviewListResponse(BaseModel):
    """Interview list response."""

    id: str = Field(..., description="Interview ID")
    title: str = Field(..., description="Interview title")
    interview_type: str = Field(..., description="Interview type")
    status: str = Field(..., description="Status")
    created_at: str = Field(..., description="Creation timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "uuid",
                "title": "Python Backend Developer",
                "interview_type": "technical",
                "status": "draft",
                "created_at": "2026-07-06T12:00:00Z",
            }
        }


# =============================================================================
# Report Request/Response Models
# =============================================================================


class ReportResponse(BaseModel):
    """Report response."""

    id: str = Field(..., description="Report ID")
    interview_id: str = Field(..., description="Interview ID")
    user_id: str = Field(..., description="User ID")
    title: str = Field(..., description="Report title")
    overall_score: float = Field(..., description="Overall score (0-100)")
    technical_score: Optional[float] = Field(None, description="Technical score")
    communication_score: Optional[float] = Field(None, description="Communication score")
    summary: Optional[str] = Field(None, description="Report summary")
    created_at: str = Field(..., description="Creation timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "uuid",
                "interview_id": "uuid",
                "user_id": "uuid",
                "title": "Interview Report - Python Backend Developer",
                "overall_score": 78.5,
                "technical_score": 82.0,
                "communication_score": 75.0,
                "summary": "Good technical knowledge...",
                "created_at": "2026-07-06T12:00:00Z",
            }
        }


class ReportListResponse(BaseModel):
    """Report list response."""

    id: str = Field(..., description="Report ID")
    interview_id: str = Field(..., description="Interview ID")
    title: str = Field(..., description="Report title")
    overall_score: float = Field(..., description="Overall score")
    created_at: str = Field(..., description="Creation timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "uuid",
                "interview_id": "uuid",
                "title": "Interview Report - Python Backend Developer",
                "overall_score": 78.5,
                "created_at": "2026-07-06T12:00:00Z",
            }
        }


# =============================================================================
# Pagination Models
# =============================================================================


class PaginationParams(BaseModel):
    """Pagination parameters."""

    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=10, ge=1, le=100, description="Items per page")
    sort_by: Optional[str] = Field(None, description="Sort field")
    sort_order: Optional[str] = Field(None, description="Sort order: asc, desc")

    class Config:
        json_schema_extra = {
            "example": {
                "page": 1,
                "limit": 10,
                "sort_by": "created_at",
                "sort_order": "desc",
            }
        }
