"""Question type value object."""
from enum import Enum


class QuestionType(str, Enum):
    """Classifies the role/purpose of a question in the interview."""

    OPENING = "OPENING"
    TECHNICAL = "TECHNICAL"
    BEHAVIORAL = "BEHAVIORAL"
    FOLLOWUP = "FOLLOWUP"
    CLOSING = "CLOSING"
