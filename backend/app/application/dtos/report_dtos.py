"""
Interview Report DTOs
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.application.dtos.common import BaseResponse


class GenerateReportRequest(BaseModel):
    """Generate interview report request"""

    session_id: UUID = Field(..., description="Interview session ID")
    include_detailed_analysis: bool = Field(
        default=True, description="Include detailed question-by-question analysis"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ReportResponse(BaseResponse):
    """Interview report response"""

    session_id: UUID = Field(..., description="Interview session ID")
    user_id: UUID = Field(..., description="User ID")
    overall_score: int = Field(
        ..., ge=0, le=100, description="Overall interview score (0-100)"
    )
    strengths: list[str] = Field(..., description="Interview strengths")
    areas_for_improvement: list[str] = Field(
        ..., description="Areas needing improvement"
    )
    detailed_feedback: str = Field(..., description="Comprehensive feedback text")
    recommendations: list[str] = Field(
        ..., description="Actionable recommendations"
    )
    generated_at: datetime = Field(..., description="Report generation timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={UUID: str},
    )


class DetailedReportResponse(BaseModel):
    """Detailed interview report with question-by-question analysis"""

    report: ReportResponse = Field(..., description="Basic report information")
    
    # Performance breakdown
    performance_by_category: dict[str, float] = Field(
        default_factory=dict,
        description="Performance scores by category (relevance, depth, clarity, confidence)",
    )
    
    # Question analysis
    question_answers: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Detailed question-answer pairs with scores",
    )
    
    # Time analysis
    time_analysis: dict[str, Any] = Field(
        default_factory=dict,
        description="Time-related metrics (total duration, average answer time, etc.)",
    )
    
    # Topic coverage
    topics_covered: list[str] = Field(
        default_factory=list, description="Topics covered in interview"
    )
    topics_to_review: list[str] = Field(
        default_factory=list, description="Topics needing more review"
    )
    
    # Comparison with benchmarks
    benchmark_comparison: Optional[dict[str, Any]] = Field(
        None, description="Comparison with other candidates or historical data"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ReportListResponse(BaseModel):
    """Report list response"""

    reports: list[ReportResponse] = Field(..., description="List of reports")
    total: int = Field(..., ge=0, description="Total number of reports")

    model_config = ConfigDict(frozen=True)


class ReportSummaryResponse(BaseModel):
    """Report summary for dashboard"""

    user_id: UUID = Field(..., description="User ID")
    total_reports: int = Field(..., ge=0, description="Total reports generated")
    average_overall_score: float = Field(
        ..., ge=0, le=100, description="Average overall score across all reports"
    )
    latest_report_id: Optional[UUID] = Field(None, description="Latest report ID")
    latest_report_date: Optional[datetime] = Field(
        None, description="Latest report date"
    )
    
    score_trend: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Score trend over time",
        example=[
            {"date": "2026-01-01", "score": 75},
            {"date": "2026-01-15", "score": 82},
        ],
    )
    
    top_strengths: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="Top 5 recurring strengths",
    )
    top_improvement_areas: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="Top 5 recurring improvement areas",
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class CompareReportsRequest(BaseModel):
    """Compare multiple reports request"""

    report_ids: list[UUID] = Field(
        ..., min_length=2, max_length=5, description="Report IDs to compare (2-5)"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class CompareReportsResponse(BaseModel):
    """Compare reports response"""

    reports: list[ReportResponse] = Field(..., description="Reports being compared")
    
    score_comparison: dict[str, list[float]] = Field(
        default_factory=dict,
        description="Score comparison across reports",
        example={
            "relevance": [85, 88, 90],
            "depth": [75, 80, 85],
        },
    )
    
    improvement_over_time: dict[str, Any] = Field(
        default_factory=dict, description="Improvement metrics over time"
    )
    
    consistent_strengths: list[str] = Field(
        default_factory=list, description="Strengths appearing in all reports"
    )
    persistent_weaknesses: list[str] = Field(
        default_factory=list, description="Weaknesses appearing in all reports"
    )
    
    recommendations: list[str] = Field(
        default_factory=list, description="Recommendations based on comparison"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ExportReportRequest(BaseModel):
    """Export report request"""

    report_id: UUID = Field(..., description="Report ID to export")
    format: str = Field(
        default="pdf", description="Export format (pdf/json/markdown)"
    )

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )


class ExportReportResponse(BaseModel):
    """Export report response"""

    report_id: UUID = Field(..., description="Report ID")
    download_url: str = Field(..., description="Download URL for exported report")
    format: str = Field(..., description="Export format")
    expires_at: datetime = Field(..., description="Download link expiration time")

    model_config = ConfigDict(
        frozen=True,
        json_encoders={UUID: str},
    )
