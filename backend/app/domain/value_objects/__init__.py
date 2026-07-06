"""
Value Objects

Immutable objects that represent values with no conceptual identity.
They are defined only by their attributes and must be validated on creation.

Key characteristics:
- Immutable (use @dataclass(frozen=True))
- Self-validating (validation in __post_init__)
- Value equality (equality based on attributes)
- No identity (two instances with same values are interchangeable)
"""
from app.domain.value_objects.email import Email
from app.domain.value_objects.password import Password, PasswordStrength
from app.domain.value_objects.score import Score, ScoreCategory
from app.domain.value_objects.duration import Duration
from app.domain.value_objects.file_info import FileInfo
from app.domain.value_objects.user_role import UserRole
from app.domain.value_objects.interview_types import (
    InterviewType,
    SessionStatus,
    QuestionType,
    DifficultyLevel,
)

__all__ = [
    # Identity & Security
    "Email",
    "Password",
    "PasswordStrength",
    "UserRole",
    # Scoring
    "Score",
    "ScoreCategory",
    # Time
    "Duration",
    # Files
    "FileInfo",
    # Interview
    "InterviewType",
    "SessionStatus",
    "QuestionType",
    "DifficultyLevel",
]
