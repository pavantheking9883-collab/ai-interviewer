"""
Interview Report Entity

Represents a comprehensive interview report with scores and feedback.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.domain.entities.base import Entity
from app.domain.value_objects import Score


@dataclass
class InterviewReport(Entity):
    """
    Interview Report domain entity.
    
    Represents a comprehensive report generated after interview completion.
    
    Business Rules:
    - Report must belong to a session
    - Must have overall score
    - Has strengths and areas for improvement
    - Can include detailed feedback and recommendations
    - Generated timestamp records when report was created
    """
    
    session_id: UUID
    overall_score: Score
    strengths: list[str] = field(default_factory=list)
    areas_for_improvement: list[str] = field(default_factory=list)
    detailed_feedback: dict[str, Any] = field(default_factory=dict)
    recommendations: dict[str, Any] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    def __post_init__(self) -> None:
        """Validate interview report on creation."""
        if not isinstance(self.overall_score, Score):
            raise TypeError(
                f"overall_score must be Score value object, got {type(self.overall_score)}"
            )
        
        if not isinstance(self.strengths, list):
            raise TypeError(f"strengths must be list, got {type(self.strengths)}")
        
        if not isinstance(self.areas_for_improvement, list):
            raise TypeError(
                f"areas_for_improvement must be list, got {type(self.areas_for_improvement)}"
            )
        
        if not isinstance(self.detailed_feedback, dict):
            raise TypeError(
                f"detailed_feedback must be dict, got {type(self.detailed_feedback)}"
            )
        
        if not isinstance(self.recommendations, dict):
            raise TypeError(
                f"recommendations must be dict, got {type(self.recommendations)}"
            )
    
    def add_strength(self, strength: str) -> None:
        """
        Add a strength to the report.
        
        Args:
            strength: Strength description
            
        Raises:
            ValueError: If strength is empty
        """
        if not strength or not strength.strip():
            raise ValueError("Strength cannot be empty")
        
        if strength not in self.strengths:
            self.strengths.append(strength.strip())
            self._mark_updated()
    
    def add_area_for_improvement(self, area: str) -> None:
        """
        Add an area for improvement to the report.
        
        Args:
            area: Area description
            
        Raises:
            ValueError: If area is empty
        """
        if not area or not area.strip():
            raise ValueError("Area for improvement cannot be empty")
        
        if area not in self.areas_for_improvement:
            self.areas_for_improvement.append(area.strip())
            self._mark_updated()
    
    def update_overall_score(self, new_score: Score) -> None:
        """
        Update overall score.
        
        Args:
            new_score: New overall score
            
        Raises:
            TypeError: If new_score is not Score value object
        """
        if not isinstance(new_score, Score):
            raise TypeError(f"new_score must be Score value object, got {type(new_score)}")
        
        self.overall_score = new_score
        self._mark_updated()
    
    def add_detailed_feedback(self, category: str, feedback: Any) -> None:
        """
        Add detailed feedback for a category.
        
        Args:
            category: Feedback category
            feedback: Feedback content
        """
        if not category or not category.strip():
            raise ValueError("Category cannot be empty")
        
        self.detailed_feedback[category.strip()] = feedback
        self._mark_updated()
    
    def add_recommendation(self, key: str, value: Any) -> None:
        """
        Add a recommendation.
        
        Args:
            key: Recommendation key
            value: Recommendation value
        """
        if not key or not key.strip():
            raise ValueError("Recommendation key cannot be empty")
        
        self.recommendations[key.strip()] = value
        self._mark_updated()
    
    def get_detailed_feedback(self, category: str, default: Any = None) -> Any:
        """
        Get detailed feedback for a category.
        
        Args:
            category: Feedback category
            default: Default value if category not found
            
        Returns:
            Feedback or default
        """
        return self.detailed_feedback.get(category, default)
    
    def get_recommendation(self, key: str, default: Any = None) -> Any:
        """
        Get recommendation value.
        
        Args:
            key: Recommendation key
            default: Default value if key not found
            
        Returns:
            Recommendation or default
        """
        return self.recommendations.get(key, default)
    
    @property
    def score_value(self) -> float:
        """Get overall score value."""
        return self.overall_score.value
    
    @property
    def score_percentage(self) -> str:
        """Get overall score as percentage."""
        return self.overall_score.percentage
    
    @property
    def grade(self) -> str:
        """Get letter grade for overall score."""
        return self.overall_score.grade
    
    @property
    def is_passing(self) -> bool:
        """Check if overall score is passing (>= 60%)."""
        return self.overall_score.is_passing(60.0)
    
    @property
    def has_strengths(self) -> bool:
        """Check if report has strengths listed."""
        return len(self.strengths) > 0
    
    @property
    def has_improvements(self) -> bool:
        """Check if report has areas for improvement listed."""
        return len(self.areas_for_improvement) > 0
    
    def get_summary(self) -> dict[str, Any]:
        """
        Get report summary.
        
        Returns:
            Dictionary with key metrics
        """
        return {
            "overall_score": self.score_value,
            "percentage": self.score_percentage,
            "grade": self.grade,
            "is_passing": self.is_passing,
            "strengths_count": len(self.strengths),
            "improvements_count": len(self.areas_for_improvement),
            "generated_at": self.generated_at.isoformat(),
        }
    
    def __str__(self) -> str:
        """Return string representation."""
        return f"InterviewReport(score={self.overall_score}, grade={self.grade})"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"InterviewReport(id={self.id}, session_id={self.session_id}, "
            f"score={self.score_value}, grade={self.grade})"
        )
