"""
Question Entity

Represents an interview question.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.domain.entities.base import Entity
from app.domain.value_objects import QuestionType, DifficultyLevel


@dataclass
class Question(Entity):
    """
    Question domain entity.
    
    Represents a question asked during an interview session.
    
    Business Rules:
    - Question must belong to a session
    - Has sequence number for ordering
    - Can have difficulty level
    - Context stores additional metadata
    """
    
    session_id: UUID
    question_text: str
    question_type: QuestionType
    sequence_number: int
    difficulty_level: DifficultyLevel | None = None
    asked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    context: dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        """Validate question on creation."""
        if not self.question_text or not self.question_text.strip():
            raise ValueError("Question text cannot be empty")
        
        if not isinstance(self.question_type, QuestionType):
            raise TypeError(
                f"question_type must be QuestionType enum, got {type(self.question_type)}"
            )
        
        if self.sequence_number < 1:
            raise ValueError(f"Sequence number must be >= 1, got {self.sequence_number}")
        
        if self.difficulty_level is not None and not isinstance(self.difficulty_level, DifficultyLevel):
            raise TypeError(
                f"difficulty_level must be DifficultyLevel enum or None, "
                f"got {type(self.difficulty_level)}"
            )
        
        if not isinstance(self.context, dict):
            raise TypeError(f"context must be dict, got {type(self.context)}")
    
    def set_difficulty(self, level: DifficultyLevel) -> None:
        """
        Set or update difficulty level.
        
        Args:
            level: New difficulty level
        """
        if not isinstance(level, DifficultyLevel):
            raise TypeError(f"level must be DifficultyLevel enum, got {type(level)}")
        
        self.difficulty_level = level
        self._mark_updated()
    
    def update_context(self, key: str, value: Any) -> None:
        """
        Update question context.
        
        Args:
            key: Context key
            value: Context value
        """
        self.context[key] = value
        self._mark_updated()
    
    def get_context(self, key: str, default: Any = None) -> Any:
        """
        Get value from question context.
        
        Args:
            key: Context key
            default: Default value if key not found
            
        Returns:
            Context value or default
        """
        return self.context.get(key, default)
    
    @property
    def is_technical(self) -> bool:
        """Check if question is technical."""
        return self.question_type == QuestionType.TECHNICAL
    
    @property
    def is_behavioral(self) -> bool:
        """Check if question is behavioral."""
        return self.question_type == QuestionType.BEHAVIORAL
    
    def __str__(self) -> str:
        """Return string representation."""
        return f"Question({self.sequence_number}: {self.question_text[:50]}...)"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"Question(id={self.id}, session_id={self.session_id}, "
            f"seq={self.sequence_number}, type={self.question_type})"
        )
