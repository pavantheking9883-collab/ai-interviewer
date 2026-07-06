"""
Domain Exceptions

Custom exceptions for domain-specific error handling.
These exceptions represent business rule violations.
"""
from app.domain.exceptions.base import DomainException
from app.domain.exceptions.validation import (
    ValidationError,
    InvalidEmailError,
    InvalidPasswordError,
    InvalidScoreError,
)
from app.domain.exceptions.entity import (
    EntityNotFoundError,
    EntityAlreadyExistsError,
    InvalidStateTransitionError,
)
from app.domain.exceptions.business_rule import (
    BusinessRuleViolationError,
    InterviewAlreadyStartedError,
    InterviewNotStartedError,
    InterviewAlreadyCompletedError,
    CannotDeleteActiveSessionError,
)

__all__ = [
    # Base
    "DomainException",
    # Validation
    "ValidationError",
    "InvalidEmailError",
    "InvalidPasswordError",
    "InvalidScoreError",
    # Entity
    "EntityNotFoundError",
    "EntityAlreadyExistsError",
    "InvalidStateTransitionError",
    # Business Rules
    "BusinessRuleViolationError",
    "InterviewAlreadyStartedError",
    "InterviewNotStartedError",
    "InterviewAlreadyCompletedError",
    "CannotDeleteActiveSessionError",
]
