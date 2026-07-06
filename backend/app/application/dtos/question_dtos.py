"""
Question DTOs
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.application.dtos.common import BaseResponse


class QuestionResponse(BaseResponse):
    """Question response"""

    session_id: UUID = Field(..., description="Interview session ID")
    question_text: str = Field(..., description="Question text")
    question_type: str = Field(
        ...,
        description="Question type (opening/technical/behavioral/follow_up/clarification/stress/closing)",
    )
    difficulty: str = Field(..., description="Difficulty level (easy/medium/hard)")
    sequence_number: int = Field(..., ge=1, description="Question sequence number")
    expected_duration_seconds: Optional[int] = Field(
        None, description="Expected answer duration in seconds"
    )
    context: dict[str, Any] = Field(
        default_factory=dict, description="Question context metadata"
    )
    asked_at: datetime = Field(..., description="Question asked timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={UUID: str},
    )


class GenerateQuestionRequest(BaseModel):
    """Generate next question request"""

    session_id: UUID = Field(..., description="Interview session ID")
    previous_answer_id: Optional[UUID] = Field(
        None, description="Previous answer ID (for follow-up questions)"
    )
    force_type: Optional[str] = Field(
        None,
        description="Force specific question type (optional)",
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class QuestionListResponse(BaseModel):
    """Question list response"""

    questions: list[QuestionResponse] = Field(..., description="List of questions")
    total: int = Field(..., ge=0, description="Total number of questions")

    model_config = ConfigDict(frozen=True)


class QuestionContextResponse(BaseModel):
    """Question context information"""

    question_id: UUID = Field(..., description="Question ID")
    related_topics: list[str] = Field(
        default_factory=list, description="Related topics"
    )
    difficulty_justification: Optional[str] = Field(
        None, description="Why this difficulty was chosen"
    )
    expected_answer_points: list[str] = Field(
        default_factory=list, description="Expected key points in answer"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )
