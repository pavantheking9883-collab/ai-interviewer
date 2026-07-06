"""
Domain Events

Events that represent significant business occurrences in the domain.
These events are raised by entities when important state changes occur.

Domain events enable:
- Event-driven architecture
- Loose coupling between components
- Audit trail
- Event sourcing (future)
- Async processing (notifications, analytics, etc.)
"""
from app.domain.events.base import DomainEvent
from app.domain.events.user_events import (
    UserRegistered,
    UserActivated,
    UserDeactivated,
    UserEmailVerified,
    UserLoggedIn,
)
from app.domain.events.interview_events import (
    InterviewSessionCreated,
    InterviewSessionStarted,
    InterviewSessionCompleted,
    InterviewSessionFailed,
    InterviewSessionCancelled,
    QuestionAsked,
    AnswerSubmitted,
    AnswerScored,
    ReportGenerated,
)
from app.domain.events.resume_events import (
    ResumeUploaded,
    ResumeParsingCompleted,
    ResumeMarkedAsPrimary,
)

__all__ = [
    # Base
    "DomainEvent",
    # User Events
    "UserRegistered",
    "UserActivated",
    "UserDeactivated",
    "UserEmailVerified",
    "UserLoggedIn",
    # Interview Events
    "InterviewSessionCreated",
    "InterviewSessionStarted",
    "InterviewSessionCompleted",
    "InterviewSessionFailed",
    "InterviewSessionCancelled",
    "QuestionAsked",
    "AnswerSubmitted",
    "AnswerScored",
    "ReportGenerated",
    # Resume Events
    "ResumeUploaded",
    "ResumeParsingCompleted",
    "ResumeMarkedAsPrimary",
]
