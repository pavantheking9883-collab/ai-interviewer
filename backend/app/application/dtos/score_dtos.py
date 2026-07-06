"""
Scoring DTOs
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.application.dtos.common import BaseResponse


class ScoreAnswerRequest(BaseModel):
    """Score answer request"""

    answer_id: UUID = Field(..., description="Answer ID to score")
    force_rescore: bool = Field(
        default=False, description="Force re-scoring even if already scored"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ScoreResponse(BaseResponse):
    """Score response"""

    answer_id: UUID = Field(..., description="Answer ID")
    relevance_score: int = Field(
        ..., ge=0, le=100, description="Relevance score (0-100)"
    )
    depth_score: int = Field(..., ge=0, le=100, description="Depth score (0-100)")
    clarity_score: int = Field(..., ge=0, le=100, description="Clarity score (0-100)")
    confidence_score: int = Field(
        ..., ge=0, le=100, description="Confidence/tone score (0-100)"
    )
    overall_score: int = Field(
        ..., ge=0, le=100, description="Overall score (0-100)"
    )
    feedback: str = Field(..., description="Detailed feedback on the answer")
    scored_at: datetime = Field(..., description="Scoring timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={UUID: str},
    )


class ScoreBreakdownResponse(BaseModel):
    """Detailed score breakdown"""

    score_id: UUID = Field(..., description="Score ID")
    answer_id: UUID = Field(..., description="Answer ID")
    
    # Score categories with justifications
    relevance: dict[str, Any] = Field(
        ...,
        description="Relevance score and justification",
        example={"score": 85, "justification": "Answer directly addresses the question"},
    )
    depth: dict[str, Any] = Field(
        ...,
        description="Depth score and justification",
        example={"score": 75, "justification": "Good detail but could go deeper"},
    )
    clarity: dict[str, Any] = Field(
        ...,
        description="Clarity score and justification",
        example={"score": 90, "justification": "Clear and well-structured response"},
    )
    confidence: dict[str, Any] = Field(
        ...,
        description="Confidence score and justification",
        example={"score": 80, "justification": "Confident delivery with minimal hesitation"},
    )
    
    overall_score: int = Field(..., ge=0, le=100, description="Overall score")
    strengths: list[str] = Field(default_factory=list, description="Answer strengths")
    weaknesses: list[str] = Field(default_factory=list, description="Answer weaknesses")
    improvement_tips: list[str] = Field(
        default_factory=list, description="Specific improvement tips"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class BatchScoreRequest(BaseModel):
    """Batch score multiple answers"""

    answer_ids: list[UUID] = Field(
        ..., min_length=1, max_length=50, description="List of answer IDs to score"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class BatchScoreResponse(BaseModel):
    """Batch scoring response"""

    scores: list[ScoreResponse] = Field(..., description="List of scores")
    total_scored: int = Field(..., ge=0, description="Total answers scored")
    failed: list[dict[str, str]] = Field(
        default_factory=list,
        description="Failed scoring attempts with error messages",
    )

    model_config = ConfigDict(frozen=True)


class ScoreStatisticsResponse(BaseModel):
    """Score statistics for a session or user"""

    entity_id: UUID = Field(..., description="Entity ID (session or user)")
    entity_type: str = Field(..., description="Entity type (session/user)")
    
    total_scores: int = Field(..., ge=0, description="Total number of scores")
    average_relevance: float = Field(..., ge=0, le=100, description="Average relevance")
    average_depth: float = Field(..., ge=0, le=100, description="Average depth")
    average_clarity: float = Field(..., ge=0, le=100, description="Average clarity")
    average_confidence: float = Field(..., ge=0, le=100, description="Average confidence")
    average_overall: float = Field(..., ge=0, le=100, description="Average overall score")
    
    score_distribution: dict[str, int] = Field(
        default_factory=dict,
        description="Score distribution by range (0-20, 21-40, etc.)",
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )
