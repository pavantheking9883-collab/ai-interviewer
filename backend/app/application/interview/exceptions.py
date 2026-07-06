"""
Interview Orchestration Exceptions

Custom exception hierarchy for Interview Orchestration Layer.
"""

from typing import Optional


class InterviewException(Exception):
    """Base exception for Interview Orchestration Layer."""

    def __init__(
        self,
        error_code: str,
        error_message: str,
        session_id: Optional[str] = None,
        is_retryable: bool = False,
        details: dict = None,
    ):
        self.error_code = error_code
        self.error_message = error_message
        self.session_id = session_id
        self.is_retryable = is_retryable
        self.details = details or {}
        super().__init__(error_message)

    def __str__(self) -> str:
        """String representation."""
        return f"InterviewException({self.error_code}): {self.error_message}"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "error_code": self.error_code,
            "error_message": self.error_message,
            "session_id": self.session_id,
            "is_retryable": self.is_retryable,
            "details": self.details,
        }


class InvalidStateTransition(InterviewException):
    """Raised when an invalid state transition is attempted."""

    def __init__(
        self,
        from_state: str,
        to_state: str,
        session_id: Optional[str] = None,
    ):
        self.from_state = from_state
        self.to_state = to_state
        super().__init__(
            error_code="INVALID_STATE_TRANSITION",
            error_message=f"Cannot transition from {from_state} to {to_state}",
            session_id=session_id,
            is_retryable=False,
        )


class SessionNotFound(InterviewException):
    """Raised when session not found."""

    def __init__(self, session_id: str):
        super().__init__(
            error_code="SESSION_NOT_FOUND",
            error_message=f"Interview session not found: {session_id}",
            session_id=session_id,
            is_retryable=False,
        )


class InterviewTimeout(InterviewException):
    """Raised when interview times out."""

    def __init__(
        self,
        session_id: str,
        timeout_type: str = "general",
        timeout_seconds: float = 0.0,
    ):
        self.timeout_type = timeout_type
        self.timeout_seconds = timeout_seconds
        super().__init__(
            error_code="INTERVIEW_TIMEOUT",
            error_message=f"Interview timed out ({timeout_type})",
            session_id=session_id,
            is_retryable=True,
        )


class SessionAlreadyActive(InterviewException):
    """Raised when trying to start already active session."""

    def __init__(self, session_id: str):
        super().__init__(
            error_code="SESSION_ALREADY_ACTIVE",
            error_message=f"Session already active: {session_id}",
            session_id=session_id,
            is_retryable=False,
        )


class MaxFollowUpsReached(InterviewException):
    """Raised when max follow-ups exceeded."""

    def __init__(self, session_id: str, max_followups: int):
        super().__init__(
            error_code="MAX_FOLLOWUPS_REACHED",
            error_message=f"Maximum follow-ups ({max_followups}) reached",
            session_id=session_id,
            is_retryable=False,
        )


class TopicsExhausted(InterviewException):
    """Raised when all topics are exhausted."""

    def __init__(self, session_id: str):
        super().__init__(
            error_code="TOPICS_EXHAUSTED",
            error_message="All interview topics exhausted",
            session_id=session_id,
            is_retryable=False,
        )
