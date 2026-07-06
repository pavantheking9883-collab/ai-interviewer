"""
Answer Submission DTOs
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.application.dtos.common import BaseResponse


class SubmitAnswerRequest(BaseModel):
    """Submit answer request"""

    question_id: UUID = Field(..., description="Question ID being answered")
    answer_text: str = Field(
        ..., min_length=1, max_length=10000, description="Answer text (transcription)"
    )
    audio_url: Optional[str] = Field(None, description="Audio recording URL")
    duration_seconds: float = Field(
        ..., gt=0, le=600, description="Answer duration in seconds (max 10 minutes)"
    )
    transcription_confidence: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Speech-to-text transcription confidence (0-1)",
    )
    metadata: Optional[dict[str, Any]] = Field(
        None, description="Additional answer metadata"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class AnswerResponse(BaseResponse):
    """Answer response"""

    question_id: UUID = Field(..., description="Question ID")
    session_id: UUID = Field(..., description="Interview session ID")
    answer_text: str = Field(..., description="Answer text")
    audio_url: Optional[str] = Field(None, description="Audio recording URL")
    duration_seconds: float = Field(..., description="Answer duration in seconds")
    transcription_confidence: Optional[float] = Field(
        None, description="Transcription confidence (0-1)"
    )
    answered_at: datetime = Field(..., description="Answer submission timestamp")
    is_scored: bool = Field(
        default=False, description="Whether answer has been scored"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={UUID: str},
    )


class AnswerListResponse(BaseModel):
    """Answer list response"""

    answers: list[AnswerResponse] = Field(..., description="List of answers")
    total: int = Field(..., ge=0, description="Total number of answers")

    model_config = ConfigDict(frozen=True)


class AnswerAnalysisRequest(BaseModel):
    """Request answer analysis"""

    answer_id: UUID = Field(..., description="Answer ID to analyze")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class AnswerAnalysisResponse(BaseModel):
    """Answer analysis result"""

    answer_id: UUID = Field(..., description="Answer ID")
    key_points_identified: list[str] = Field(
        default_factory=list, description="Key points identified in answer"
    )
    missing_points: list[str] = Field(
        default_factory=list, description="Missing key points"
    )
    technical_accuracy: Optional[float] = Field(
        None, ge=0, le=100, description="Technical accuracy score (0-100)"
    )
    communication_quality: Optional[float] = Field(
        None, ge=0, le=100, description="Communication quality score (0-100)"
    )
    suggestions: list[str] = Field(
        default_factory=list, description="Improvement suggestions"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )
