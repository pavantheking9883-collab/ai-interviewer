"""
Common DTOs shared across multiple modules
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PaginationRequest(BaseModel):
    """Pagination parameters for list endpoints"""

    skip: int = Field(default=0, ge=0, description="Number of records to skip")
    limit: int = Field(
        default=20, ge=1, le=100, description="Maximum number of records to return"
    )

    model_config = ConfigDict(frozen=True)


class PaginationResponse(BaseModel):
    """Pagination metadata for list responses"""

    total: int = Field(..., ge=0, description="Total number of records")
    skip: int = Field(..., ge=0, description="Number of records skipped")
    limit: int = Field(..., ge=1, description="Number of records returned")
    has_more: bool = Field(..., description="Whether more records are available")

    model_config = ConfigDict(frozen=True)


class BaseResponse(BaseModel):
    """Base response with common fields"""

    id: UUID = Field(..., description="Unique identifier")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(
        from_attributes=True,  # Allow from ORM
        json_encoders={UUID: str},  # Serialize UUID as string
    )


class ErrorDetail(BaseModel):
    """Error detail structure"""

    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    field: Optional[str] = Field(None, description="Field that caused the error")

    model_config = ConfigDict(frozen=True)


class ErrorResponse(BaseModel):
    """Standard error response"""

    error: ErrorDetail = Field(..., description="Error details")
    request_id: Optional[str] = Field(None, description="Request ID for tracking")

    model_config = ConfigDict(frozen=True)


class SuccessResponse(BaseModel):
    """Generic success response"""

    success: bool = Field(True, description="Operation success status")
    message: str = Field(..., description="Success message")

    model_config = ConfigDict(frozen=True)
