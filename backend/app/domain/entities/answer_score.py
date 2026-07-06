"""
Answer Score Entity

Represents a score for an answer in a specific category.
"""
from dataclasses import dataclass
from uuid import UUID

from app.domain.entities.base import Entity
from app.domain.value_objects import Score, ScoreCategory


@dataclass
class AnswerScore(Entity):
    """
    Answer Score domain entity.
    
    Represents a score given to an answer in a specific category.
    
    Business Rules:
    - Score must belong to an answer
    - Must have a valid Score value object
    - Can have optional feedback text
    - Scores are categorized (technical, communication, etc.)
    """
    
    answer_id: UUID
    score: Score
    feedback: str | None = None
    
    def __post_init__(self) -> None:
        """Validate answer score on creation."""
        if not isinstance(self.score, Score):
            raise TypeError(f"score must be Score value object, got {type(self.score)}")
    
    def update_score(self, new_score: Score) -> None:
        """
        Update score value.
        
        Args:
            new_score: New score value
            
        Raises:
            TypeError: If new_score is not Score value object
        """
        if not isinstance(new_score, Score):
            raise TypeError(f"new_score must be Score value object, got {type(new_score)}")
        
        self.score = new_score
        self._mark_updated()
    
    def update_feedback(self, feedback: str) -> None:
        """
        Update or set feedback text.
        
        Args:
            feedback: Feedback text
            
        Raises:
            ValueError: If feedback is empty
        """
        if not feedback or not feedback.strip():
            raise ValueError("Feedback cannot be empty")
        
        self.feedback = feedback.strip()
        self._mark_updated()
    
    def clear_feedback(self) -> None:
        """Remove feedback text."""
        if self.feedback is not None:
            self.feedback = None
            self._mark_updated()
    
    @property
    def category(self) -> ScoreCategory | None:
        """Get score category."""
        return self.score.category
    
    @property
    def value(self) -> float:
        """Get score value."""
        return self.score.value
    
    @property
    def percentage(self) -> str:
        """Get score as percentage."""
        return self.score.percentage
    
    @property
    def grade(self) -> str:
        """Get letter grade."""
        return self.score.grade
    
    def is_passing(self, threshold: float = 60.0) -> bool:
        """
        Check if score meets passing threshold.
        
        Args:
            threshold: Minimum percentage to pass
            
        Returns:
            True if passing
        """
        return self.score.is_passing(threshold)
    
    def __str__(self) -> str:
        """Return string representation."""
        return f"AnswerScore({self.score})"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"AnswerScore(id={self.id}, answer_id={self.answer_id}, "
            f"score={self.score.value}, category={self.category})"
        )
