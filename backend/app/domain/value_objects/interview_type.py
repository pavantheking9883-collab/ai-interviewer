"""Interview type value object."""
from enum import Enum


class InterviewType(str, Enum):
    """Defines the category/type of an interview session."""

    HR = "HR"
    TECHNICAL = "TECHNICAL"
    BEHAVIORAL = "BEHAVIORAL"
    MIXED = "MIXED"
