"""
Resume Management DTOs
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.application.dtos.common import BaseResponse


class UploadResumeRequest(BaseModel):
    """Resume upload request"""

    file_name: str = Field(..., max_length=255, description="Original file name")
    file_type: str = Field(
        ...,
        description="MIME type (application/pdf, application/msword, etc.)",
    )
    file_size_bytes: int = Field(
        ..., gt=0, le=10 * 1024 * 1024, description="File size in bytes (max 10MB)"
    )
    file_url: str = Field(..., description="File storage URL or path")

    @field_validator("file_type")
    @classmethod
    def validate_file_type(cls, v: str) -> str:
        """Validate file type is supported"""
        allowed_types = [
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "text/plain",
        ]
        if v not in allowed_types:
            raise ValueError(f"Unsupported file type. Allowed: {', '.join(allowed_types)}")
        return v

    model_config = ConfigDict(frozen=True)


class ResumeResponse(BaseResponse):
    """Resume information response"""

    user_id: UUID = Field(..., description="User ID who owns the resume")
    file_name: str = Field(..., description="Original file name")
    file_type: str = Field(..., description="MIME type")
    file_size_bytes: int = Field(..., description="File size in bytes")
    file_url: str = Field(..., description="File storage URL")
    is_primary: bool = Field(..., description="Is this the primary resume")
    uploaded_at: datetime = Field(..., description="Upload timestamp")
    parsed_at: Optional[datetime] = Field(None, description="Parsing completion timestamp")
    parsing_status: str = Field(
        ..., description="Parsing status (pending/processing/completed/failed)"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={UUID: str},
    )


class ResumeParsedDataResponse(BaseModel):
    """Parsed resume data response"""

    resume_id: UUID = Field(..., description="Resume ID")
    parsed_data: dict[str, Any] = Field(..., description="Parsed resume data (JSON)")
    skills: list[str] = Field(default_factory=list, description="Extracted skills")
    experience_years: Optional[float] = Field(
        None, description="Total years of experience"
    )
    education: list[dict[str, Any]] = Field(
        default_factory=list, description="Education history"
    )
    work_history: list[dict[str, Any]] = Field(
        default_factory=list, description="Work history"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class SetPrimaryResumeRequest(BaseModel):
    """Set primary resume request"""

    resume_id: UUID = Field(..., description="Resume ID to set as primary")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ResumeListResponse(BaseModel):
    """Resume list response"""

    resumes: list[ResumeResponse] = Field(..., description="List of resumes")
    total: int = Field(..., ge=0, description="Total number of resumes")

    model_config = ConfigDict(frozen=True)


class DeleteResumeRequest(BaseModel):
    """Delete resume request"""

    resume_id: UUID = Field(..., description="Resume ID to delete")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ResumeParsingStatusResponse(BaseModel):
    """Resume parsing status response"""

    resume_id: UUID = Field(..., description="Resume ID")
    status: str = Field(
        ..., description="Parsing status (pending/processing/completed/failed)"
    )
    progress_percentage: Optional[int] = Field(
        None, ge=0, le=100, description="Parsing progress percentage"
    )
    error_message: Optional[str] = Field(None, description="Error message if failed")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )
