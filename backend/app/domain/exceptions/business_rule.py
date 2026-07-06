"""
Business Rule Exceptions

Exceptions for business rule violations.
"""
from uuid import UUID

from app.domain.exceptions.base import DomainException


class BusinessRuleViolationError(DomainException):
    """Base class for business rule violations."""
    
    def __init__(self, message: str, rule_name: str | None = None) -> None:
        """
        Initialize business rule violation.
        
        Args:
            message: Error message
            rule_name: Optional rule identifier
        """
        self.rule_name = rule_name
        super().__init__(message, code="BUSINESS_RULE_VIOLATION")


class InterviewAlreadyStartedError(BusinessRuleViolationError):
    """Raised when trying to start an already started interview."""
    
    def __init__(self, session_id: UUID) -> None:
        super().__init__(
            f"Interview session {session_id} has already been started",
            rule_name="INTERVIEW_ALREADY_STARTED"
        )
        self.session_id = session_id


class InterviewNotStartedError(BusinessRuleViolationError):
    """Raised when trying to perform action on interview that hasn't started."""
    
    def __init__(self, session_id: UUID, action: str) -> None:
        super().__init__(
            f"Cannot {action} interview session {session_id}: interview not started",
            rule_name="INTERVIEW_NOT_STARTED"
        )
        self.session_id = session_id
        self.action = action


class InterviewAlreadyCompletedError(BusinessRuleViolationError):
    """Raised when trying to modify completed interview."""
    
    def __init__(self, session_id: UUID) -> None:
        super().__init__(
            f"Interview session {session_id} is already completed",
            rule_name="INTERVIEW_ALREADY_COMPLETED"
        )
        self.session_id = session_id


class CannotDeleteActiveSessionError(BusinessRuleViolationError):
    """Raised when trying to delete an active interview session."""
    
    def __init__(self, session_id: UUID) -> None:
        super().__init__(
            f"Cannot delete interview session {session_id}: session is active",
            rule_name="CANNOT_DELETE_ACTIVE_SESSION"
        )
        self.session_id = session_id
