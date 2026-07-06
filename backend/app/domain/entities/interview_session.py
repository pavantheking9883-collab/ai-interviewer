"""
Interview Session Entity

Represents an interview session with state management and business logic.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.domain.entities.base import Entity
from app.domain.value_objects import InterviewType, SessionStatus, Duration
from app.domain.exceptions import (
    InvalidStateTransitionError,
    InterviewAlreadyStartedError,
    InterviewNotStartedError,
    InterviewAlreadyCompletedError,
)


@dataclass
class InterviewSession(Entity):
    """
    Interview Session domain entity.
    
    Manages the lifecycle of an interview session with state transitions.
    
    Business Rules:
    - Session must belong to a user
    - Session can optionally reference resume and job description
    - Status transitions must be valid (state machine)
    - Can only be started once
    - Must be started before completing
    - Duration calculated from start/end times
    - Context can store interview-specific data
    """
    
    user_id: UUID
    interview_type: InterviewType
    status: SessionStatus = SessionStatus.PENDING
    resume_id: UUID | None = None
    job_description_id: UUID | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    context: dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        """Validate interview session on creation."""
        if not isinstance(self.interview_type, InterviewType):
            raise TypeError(
                f"interview_type must be InterviewType enum, got {type(self.interview_type)}"
            )
        
        if not isinstance(self.status, SessionStatus):
            raise TypeError(
                f"status must be SessionStatus enum, got {type(self.status)}"
            )
        
        if not isinstance(self.context, dict):
            raise TypeError(f"context must be dict, got {type(self.context)}")
    
    def start(self) -> None:
        """
        Start the interview session.
        
        Transitions status from PENDING to IN_PROGRESS.
        Records start timestamp.
        
        Raises:
            InterviewAlreadyStartedError: If session already started
            InvalidStateTransitionError: If current status doesn't allow start
        """
        if self.status == SessionStatus.IN_PROGRESS:
            raise InterviewAlreadyStartedError(self.id)
        
        if self.status.is_terminal:
            raise InvalidStateTransitionError(
                current_state=str(self.status),
                target_state=str(SessionStatus.IN_PROGRESS),
                entity_type="InterviewSession"
            )
        
        if not self.status.can_transition_to(SessionStatus.IN_PROGRESS):
            raise InvalidStateTransitionError(
                current_state=str(self.status),
                target_state=str(SessionStatus.IN_PROGRESS),
                entity_type="InterviewSession"
            )
        
        self.status = SessionStatus.IN_PROGRESS
        self.started_at = datetime.now(timezone.utc)
        self._mark_updated()
        
        # Emit domain event
        from app.domain.events.interview_events import InterviewSessionStarted
        self._add_domain_event(InterviewSessionStarted(
            session_id=self.id,
            user_id=self.user_id,
            interview_type=str(self.interview_type)
        ))
    
    def complete(self) -> None:
        """
        Complete the interview session successfully.
        
        Transitions status to COMPLETED.
        Records end timestamp.
        
        Raises:
            InterviewNotStartedError: If session not started
            InterviewAlreadyCompletedError: If already completed
            InvalidStateTransitionError: If transition not allowed
        """
        if self.status != SessionStatus.IN_PROGRESS:
            if self.status == SessionStatus.PENDING:
                raise InterviewNotStartedError(self.id, "complete")
            elif self.status == SessionStatus.COMPLETED:
                raise InterviewAlreadyCompletedError(self.id)
        
        if not self.status.can_transition_to(SessionStatus.COMPLETED):
            raise InvalidStateTransitionError(
                current_state=str(self.status),
                target_state=str(SessionStatus.COMPLETED),
                entity_type="InterviewSession"
            )
        
        self.status = SessionStatus.COMPLETED
        self.ended_at = datetime.now(timezone.utc)
        self._mark_updated()
        
        # Emit domain event
        duration = self.get_duration()
        question_count = self.context.get("question_count", 0)
        
        from app.domain.events.interview_events import InterviewSessionCompleted
        self._add_domain_event(InterviewSessionCompleted(
            session_id=self.id,
            user_id=self.user_id,
            interview_type=str(self.interview_type),
            duration_seconds=duration.seconds if duration else 0,
            question_count=question_count
        ))
    
    def fail(self, reason: str | None = None) -> None:
        """
        Mark interview session as failed.
        
        Transitions status to FAILED.
        Records end timestamp and optional failure reason.
        
        Args:
            reason: Optional failure reason
            
        Raises:
            InvalidStateTransitionError: If transition not allowed
        """
        if not self.status.can_transition_to(SessionStatus.FAILED):
            raise InvalidStateTransitionError(
                current_state=str(self.status),
                target_state=str(SessionStatus.FAILED),
                entity_type="InterviewSession"
            )
        
        self.status = SessionStatus.FAILED
        self.ended_at = datetime.now(timezone.utc)
        
        if reason:
            self.context["failure_reason"] = reason
        
        self._mark_updated()
    
    def cancel(self, reason: str | None = None) -> None:
        """
        Cancel the interview session.
        
        Transitions status to CANCELLED.
        Records end timestamp and optional cancellation reason.
        
        Args:
            reason: Optional cancellation reason
            
        Raises:
            InvalidStateTransitionError: If transition not allowed
        """
        if not self.status.can_transition_to(SessionStatus.CANCELLED):
            raise InvalidStateTransitionError(
                current_state=str(self.status),
                target_state=str(SessionStatus.CANCELLED),
                entity_type="InterviewSession"
            )
        
        self.status = SessionStatus.CANCELLED
        self.ended_at = datetime.now(timezone.utc)
        
        if reason:
            self.context["cancellation_reason"] = reason
        
        self._mark_updated()
    
    def get_duration(self) -> Duration | None:
        """
        Calculate interview duration.
        
        Returns:
            Duration if interview has ended, None otherwise
        """
        if not self.started_at or not self.ended_at:
            return None
        
        delta = self.ended_at - self.started_at
        return Duration(int(delta.total_seconds()))
    
    def is_in_progress(self) -> bool:
        """Check if interview is currently in progress."""
        return self.status == SessionStatus.IN_PROGRESS
    
    def is_completed(self) -> bool:
        """Check if interview is completed."""
        return self.status == SessionStatus.COMPLETED
    
    def is_terminal(self) -> bool:
        """Check if interview is in terminal state."""
        return self.status.is_terminal
    
    def update_context(self, key: str, value: Any) -> None:
        """
        Update interview context.
        
        Args:
            key: Context key
            value: Context value
        """
        self.context[key] = value
        self._mark_updated()
    
    def get_context(self, key: str, default: Any = None) -> Any:
        """
        Get value from interview context.
        
        Args:
            key: Context key
            default: Default value if key not found
            
        Returns:
            Context value or default
        """
        return self.context.get(key, default)
    
    @property
    def duration_seconds(self) -> int | None:
        """Get duration in seconds."""
        duration = self.get_duration()
        return duration.seconds if duration else None
    
    def __str__(self) -> str:
        """Return string representation."""
        return f"InterviewSession({self.interview_type}, {self.status})"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"InterviewSession(id={self.id}, user_id={self.user_id}, "
            f"type={self.interview_type}, status={self.status})"
        )
