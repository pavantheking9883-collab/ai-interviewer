"""
Domain Entities

Rich domain entities with business logic and invariants.
These entities encapsulate business rules and maintain their own consistency.

Key characteristics:
- Have identity (defined by unique ID)
- Mutable (state can change over time)
- Encapsulate business logic
- Enforce invariants
- Emit domain events
"""
from app.domain.entities.base import Entity
from app.domain.entities.user import User
from app.domain.entities.resume import Resume
from app.domain.entities.interview_session import InterviewSession
from app.domain.entities.question import Question
from app.domain.entities.answer import Answer
from app.domain.entities.answer_score import AnswerScore
from app.domain.entities.interview_report import InterviewReport

__all__ = [
    "Entity",
    "User",
    "Resume",
    "InterviewSession",
    "Question",
    "Answer",
    "AnswerScore",
    "InterviewReport",
]
