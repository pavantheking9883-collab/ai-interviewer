"""
Interview Session DTOs
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.application.dtos.common import BaseResponse


class StartInterviewRequest(BaseModel):
    """Start interview session request"""

    interview_type: str = Field(
        ...,
        description="Interview type (technical/hr/behavioral)",
    )
    resume_id: Optional[UUID] = Field(
        None, description="Resume ID to base interview on"
    )
    job_description_id: Optional[UUID] = Field(
        None, description="Job description ID to base interview on"
    )
    difficulty_level: Optional[str] = Field(
        None, description="Difficulty level (easy/medium/hard)"
    )

    @field_validator("interview_type")
    @classmethod
    def validate_interview_type(cls, v: str) -> str:
        """Validate interview type"""
        allowed_types = ["technical", "hr", "behavioral"]
        if v.lower() not in allowed_types:
            raise ValueError(f"Invalid interview type. Allowed: {', '.join(allowed_types)}")
        return v.lower()

    @field_validator("difficulty_level")
    @classmethod
    def validate_difficulty_level(cls, v: Optional[str]) -> Optional[str]:
        """Validate difficulty level"""
        if v is None:
            return v
        allowed_levels = ["easy", "medium", "hard"]
        if v.lower() not in allowed_levels:
            raise ValueError(f"Invalid difficulty level. Allowed: {', '.join(allowed_levels)}")
        return v.lower()

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class InterviewSessionResponse(BaseResponse):
    """Interview session response"""

    user_id: UUID = Field(..., description="User ID")
    interview_type: str = Field(..., description="Interview type")
    status: str = Field(
        ...,
        description="Session status (pending/in_progress/paused/completed/failed/abandoned)",
    )
    resume_id: Optional[UUID] = Field(None, description="Resume ID")
    job_description_id: Optional[UUID] = Field(None, description="Job description ID")
    started_at: Optional[datetime] = Field(None, description="Start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Completion timestamp")
    duration_seconds: Optional[int] = Field(
        None, description="Interview duration in seconds"
    )
    total_questions: int = Field(
        default=0, ge=0, description="Total number of questions asked"
    )
    total_answers: int = Field(
        default=0, ge=0, description="Total number of answers submitted"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={UUID: str},
    )


class InterviewContextResponse(BaseModel):
    """Interview context information"""

    session_id: UUID = Field(..., description="Interview session ID")
    context: dict[str, Any] = Field(
        default_factory=dict, description="Interview context data"
    )
    topics_covered: list[str] = Field(
        default_factory=list, description="Topics covered so far"
    )
    difficulty_progression: list[str] = Field(
        default_factory=list, description="Difficulty level progression"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class PauseInterviewRequest(BaseModel):
    """Pause interview request"""

    session_id: UUID = Field(..., description="Interview session ID")
    reason: Optional[str] = Field(None, max_length=500, description="Pause reason")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ResumeInterviewRequest(BaseModel):
    """Resume paused interview request"""

    session_id: UUID = Field(..., description="Interview session ID")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class CompleteInterviewRequest(BaseModel):
    """Complete interview request"""

    session_id: UUID = Field(..., description="Interview session ID")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class CancelInterviewRequest(BaseModel):
    """Cancel interview request"""

    session_id: UUID = Field(..., description="Interview session ID")
    reason: Optional[str] = Field(None, max_length=500, description="Cancellation reason")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class InterviewListResponse(BaseModel):
    """Interview session list response"""

    sessions: list[InterviewSessionResponse] = Field(
        ..., description="List of interview sessions"
    )
    total: int = Field(..., ge=0, description="Total number of sessions")

    model_config = ConfigDict(frozen=True)


class InterviewStatisticsResponse(BaseModel):
    """User interview statistics"""

    user_id: UUID = Field(..., description="User ID")
    total_interviews: int = Field(..., ge=0, description="Total interviews conducted")
    completed_interviews: int = Field(..., ge=0, description="Completed interviews")
    average_score: Optional[float] = Field(
        None, ge=0, le=100, description="Average overall score"
    )
    total_duration_minutes: int = Field(
        ..., ge=0, description="Total interview duration in minutes"
    )
    by_type: dict[str, int] = Field(
        default_factory=dict, description="Interview counts by type"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )
