"""
Score Value Object

Represents a numeric score with category and validation.
"""
from dataclasses import dataclass
from enum import Enum


class ScoreCategory(Enum):
    """Score categories for interview evaluation."""
    TECHNICAL_ACCURACY = "technical_accuracy"
    COMMUNICATION = "communication"
    PROBLEM_SOLVING = "problem_solving"
    DEPTH_OF_KNOWLEDGE = "depth_of_knowledge"
    CLARITY = "clarity"
    CONFIDENCE = "confidence"
    COMPLETENESS = "completeness"
    STRUCTURE = "structure"
    EXAMPLES = "examples"
    BEHAVIORAL_RESPONSE = "behavioral_response"


@dataclass(frozen=True)
class Score:
    """
    Immutable score value object.
    
    Represents a score between 0 and 100 with optional category.
    
    Examples:
        >>> score = Score(85.5, ScoreCategory.TECHNICAL_ACCURACY)
        >>> score.value
        85.5
        >>> score.percentage
        '85.50%'
        >>> score.grade
        'B'
        
        >>> Score(150)  # Raises ValueError
    """
    
    value: float
    category: ScoreCategory | None = None
    max_value: float = 100.0
    
    def __post_init__(self) -> None:
        """Validate score on creation."""
        if not isinstance(self.value, (int, float)):
            raise TypeError(f"Score value must be numeric, got {type(self.value)}")
        
        if not isinstance(self.max_value, (int, float)):
            raise TypeError(f"Max value must be numeric, got {type(self.max_value)}")
        
        if self.max_value <= 0:
            raise ValueError("Max value must be positive")
        
        if self.value < 0:
            raise ValueError(f"Score cannot be negative: {self.value}")
        
        if self.value > self.max_value:
            raise ValueError(
                f"Score {self.value} exceeds maximum {self.max_value}"
            )
        
        if self.category is not None and not isinstance(self.category, ScoreCategory):
            raise TypeError(
                f"Category must be ScoreCategory enum, got {type(self.category)}"
            )
    
    def __str__(self) -> str:
        """Return score as string."""
        if self.category:
            return f"{self.value:.2f}/{self.max_value} ({self.category.value})"
        return f"{self.value:.2f}/{self.max_value}"
    
    def __repr__(self) -> str:
        """Return representation."""
        if self.category:
            return f"Score({self.value}, {self.category})"
        return f"Score({self.value})"
    
    @property
    def percentage(self) -> str:
        """Get score as percentage string."""
        pct = (self.value / self.max_value) * 100
        return f"{pct:.2f}%"
    
    @property
    def normalized(self) -> float:
        """Get normalized score (0.0 to 1.0)."""
        return self.value / self.max_value
    
    @property
    def grade(self) -> str:
        """
        Get letter grade based on score.
        
        Grading scale:
        - A: 90-100%
        - B: 80-89%
        - C: 70-79%
        - D: 60-69%
        - F: 0-59%
        """
        pct = (self.value / self.max_value) * 100
        
        if pct >= 90:
            return "A"
        elif pct >= 80:
            return "B"
        elif pct >= 70:
            return "C"
        elif pct >= 60:
            return "D"
        else:
            return "F"
    
    def is_passing(self, threshold: float = 60.0) -> bool:
        """
        Check if score meets passing threshold.
        
        Args:
            threshold: Minimum percentage to pass (default 60%)
            
        Returns:
            True if score >= threshold
        """
        pct = (self.value / self.max_value) * 100
        return pct >= threshold
    
    def __lt__(self, other: "Score") -> bool:
        """Compare scores using normalized values."""
        if not isinstance(other, Score):
            return NotImplemented
        return self.normalized < other.normalized
    
    def __le__(self, other: "Score") -> bool:
        """Compare scores using normalized values."""
        if not isinstance(other, Score):
            return NotImplemented
        return self.normalized <= other.normalized
    
    def __gt__(self, other: "Score") -> bool:
        """Compare scores using normalized values."""
        if not isinstance(other, Score):
            return NotImplemented
        return self.normalized > other.normalized
    
    def __ge__(self, other: "Score") -> bool:
        """Compare scores using normalized values."""
        if not isinstance(other, Score):
            return NotImplemented
        return self.normalized >= other.normalized
    
    @classmethod
    def from_percentage(
        cls,
        percentage: float,
        category: ScoreCategory | None = None,
        max_value: float = 100.0
    ) -> "Score":
        """
        Create score from percentage (0-100).
        
        Args:
            percentage: Percentage value (0-100)
            category: Optional score category
            max_value: Maximum score value
            
        Returns:
            Score instance
        """
        if not 0 <= percentage <= 100:
            raise ValueError(f"Percentage must be between 0 and 100, got {percentage}")
        
        value = (percentage / 100) * max_value
        return cls(value, category, max_value)
