"""
Interview Type Value Objects

Represents different types of interviews and their characteristics.
"""
from enum import Enum


class InterviewType(Enum):
    """Types of interviews supported by the platform."""
    TECHNICAL = "technical"
    HR = "hr"
    BEHAVIORAL = "behavioral"
    
    def __str__(self) -> str:
        """Return type as string."""
        return self.value
    
    @property
    def display_name(self) -> str:
        """Get human-readable type name."""
        return self.value.replace("_", " ").title()
    
    @property
    def description(self) -> str:
        """Get description of interview type."""
        descriptions = {
            InterviewType.TECHNICAL: "Technical skills assessment with coding and problem-solving",
            InterviewType.HR: "Human resources interview focusing on fit and background",
            InterviewType.BEHAVIORAL: "Behavioral interview using STAR method and past experiences",
        }
        return descriptions[self]
    
    @property
    def typical_duration_minutes(self) -> int:
        """Get typical duration for this interview type."""
        durations = {
            InterviewType.TECHNICAL: 45,
            InterviewType.HR: 30,
            InterviewType.BEHAVIORAL: 40,
        }
        return durations[self]
    
    @property
    def typical_question_count(self) -> int:
        """Get typical number of questions."""
        counts = {
            InterviewType.TECHNICAL: 8,
            InterviewType.HR: 10,
            InterviewType.BEHAVIORAL: 7,
        }
        return counts[self]
    
    @classmethod
    def from_string(cls, value: str) -> "InterviewType":
        """
        Create InterviewType from string value.
        
        Args:
            value: String representation
            
        Returns:
            InterviewType enum
            
        Raises:
            ValueError: If value is not valid type
        """
        value_lower = value.lower().strip()
        for itype in cls:
            if itype.value == value_lower:
                return itype
        raise ValueError(
            f"Invalid interview type: {value}. "
            f"Valid types: {', '.join([t.value for t in cls])}"
        )


class SessionStatus(Enum):
    """Status of an interview session."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    
    def __str__(self) -> str:
        """Return status as string."""
        return self.value
    
    @property
    def display_name(self) -> str:
        """Get human-readable status name."""
        return self.value.replace("_", " ").title()
    
    @property
    def is_terminal(self) -> bool:
        """Check if status is terminal (no further transitions)."""
        return self in {
            SessionStatus.COMPLETED,
            SessionStatus.FAILED,
            SessionStatus.CANCELLED,
        }
    
    @property
    def is_active(self) -> bool:
        """Check if session is currently active."""
        return self == SessionStatus.IN_PROGRESS
    
    def can_transition_to(self, new_status: "SessionStatus") -> bool:
        """
        Check if transition to new status is valid.
        
        Valid transitions:
        - PENDING -> IN_PROGRESS, CANCELLED
        - IN_PROGRESS -> COMPLETED, FAILED, CANCELLED
        - Terminal states -> No transitions
        
        Args:
            new_status: Target status
            
        Returns:
            True if transition is valid
        """
        if self.is_terminal:
            return False
        
        valid_transitions = {
            SessionStatus.PENDING: {
                SessionStatus.IN_PROGRESS,
                SessionStatus.CANCELLED,
            },
            SessionStatus.IN_PROGRESS: {
                SessionStatus.COMPLETED,
                SessionStatus.FAILED,
                SessionStatus.CANCELLED,
            },
        }
        
        return new_status in valid_transitions.get(self, set())
    
    @classmethod
    def from_string(cls, value: str) -> "SessionStatus":
        """
        Create SessionStatus from string value.
        
        Args:
            value: String representation
            
        Returns:
            SessionStatus enum
            
        Raises:
            ValueError: If value is not valid status
        """
        value_lower = value.lower().strip()
        for status in cls:
            if status.value == value_lower:
                return status
        raise ValueError(
            f"Invalid session status: {value}. "
            f"Valid statuses: {', '.join([s.value for s in cls])}"
        )


class QuestionType(Enum):
    """Type of interview question."""
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    SITUATIONAL = "situational"
    BACKGROUND = "background"
    
    def __str__(self) -> str:
        """Return type as string."""
        return self.value
    
    @property
    def display_name(self) -> str:
        """Get human-readable type name."""
        return self.value.replace("_", " ").title()
    
    @classmethod
    def from_string(cls, value: str) -> "QuestionType":
        """
        Create QuestionType from string value.
        
        Args:
            value: String representation
            
        Returns:
            QuestionType enum
            
        Raises:
            ValueError: If value is not valid type
        """
        value_lower = value.lower().strip()
        for qtype in cls:
            if qtype.value == value_lower:
                return qtype
        raise ValueError(
            f"Invalid question type: {value}. "
            f"Valid types: {', '.join([t.value for t in cls])}"
        )


class DifficultyLevel(Enum):
    """Difficulty level of a question."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    
    def __str__(self) -> str:
        """Return level as string."""
        return self.value
    
    @property
    def display_name(self) -> str:
        """Get human-readable level name."""
        return self.value.capitalize()
    
    @property
    def numeric_value(self) -> int:
        """Get numeric representation (1-3)."""
        values = {
            DifficultyLevel.EASY: 1,
            DifficultyLevel.MEDIUM: 2,
            DifficultyLevel.HARD: 3,
        }
        return values[self]
    
    def __lt__(self, other: "DifficultyLevel") -> bool:
        """Compare difficulty levels."""
        if not isinstance(other, DifficultyLevel):
            return NotImplemented
        return self.numeric_value < other.numeric_value
    
    def __le__(self, other: "DifficultyLevel") -> bool:
        """Compare difficulty levels."""
        if not isinstance(other, DifficultyLevel):
            return NotImplemented
        return self.numeric_value <= other.numeric_value
    
    def __gt__(self, other: "DifficultyLevel") -> bool:
        """Compare difficulty levels."""
        if not isinstance(other, DifficultyLevel):
            return NotImplemented
        return self.numeric_value > other.numeric_value
    
    def __ge__(self, other: "DifficultyLevel") -> bool:
        """Compare difficulty levels."""
        if not isinstance(other, DifficultyLevel):
            return NotImplemented
        return self.numeric_value >= other.numeric_value
    
    @classmethod
    def from_string(cls, value: str) -> "DifficultyLevel":
        """
        Create DifficultyLevel from string value.
        
        Args:
            value: String representation
            
        Returns:
            DifficultyLevel enum
            
        Raises:
            ValueError: If value is not valid level
        """
        value_lower = value.lower().strip()
        for level in cls:
            if level.value == value_lower:
                return level
        raise ValueError(
            f"Invalid difficulty level: {value}. "
            f"Valid levels: {', '.join([l.value for l in cls])}"
        )
