"""
Interview Domain Events

Events related to interview sessions and their lifecycle.
"""
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.domain.events.base import DomainEvent


@dataclass(frozen=True)
class InterviewSessionCreated(DomainEvent):
    """
    Event raised when a new interview session is created.
    
    Attributes:
        session_id: ID of the interview session
        user_id: ID of the user taking the interview
        interview_type: Type of interview (technical, hr, behavioral)
        resume_id: Optional resume ID
        job_description_id: Optional job description ID
    """
    session_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    interview_type: str = ""
    resume_id: UUID | None = None
    job_description_id: UUID | None = None


@dataclass(frozen=True)
class InterviewSessionStarted(DomainEvent):
    """
    Event raised when an interview session starts.
    
    Attributes:
        session_id: ID of the interview session
        user_id: ID of the user
        interview_type: Type of interview
    """
    session_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    interview_type: str = ""


@dataclass(frozen=True)
class InterviewSessionCompleted(DomainEvent):
    """
    Event raised when an interview session completes successfully.
    
    Attributes:
        session_id: ID of the interview session
        user_id: ID of the user
        interview_type: Type of interview
        duration_seconds: Duration of the interview in seconds
        question_count: Number of questions asked
    """
    session_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    interview_type: str = ""
    duration_seconds: int = 0
    question_count: int = 0


@dataclass(frozen=True)
class InterviewSessionFailed(DomainEvent):
    """
    Event raised when an interview session fails.
    
    Attributes:
        session_id: ID of the interview session
        user_id: ID of the user
        interview_type: Type of interview
        reason: Reason for failure
    """
    session_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    interview_type: str = ""
    reason: str | None = None


@dataclass(frozen=True)
class InterviewSessionCancelled(DomainEvent):
    """
    Event raised when an interview session is cancelled.
    
    Attributes:
        session_id: ID of the interview session
        user_id: ID of the user
        interview_type: Type of interview
        reason: Reason for cancellation
    """
    session_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    interview_type: str = ""
    reason: str | None = None


@dataclass(frozen=True)
class QuestionAsked(DomainEvent):
    """
    Event raised when a question is asked during an interview.
    
    Attributes:
        question_id: ID of the question
        session_id: ID of the interview session
        question_text: The question text
        question_type: Type of question (technical, behavioral, etc.)
        sequence_number: Question sequence in the interview
    """
    question_id: UUID = field(default_factory=uuid4)
    session_id: UUID = field(default_factory=uuid4)
    question_text: str = ""
    question_type: str = ""
    sequence_number: int = 0


@dataclass(frozen=True)
class AnswerSubmitted(DomainEvent):
    """
    Event raised when a user submits an answer.
    
    Attributes:
        answer_id: ID of the answer
        session_id: ID of the interview session
        question_id: ID of the question
        answer_text: The answer text (transcription)
        has_audio: Whether audio was recorded
        word_count: Number of words in answer
        duration_seconds: Time taken to answer
    """
    answer_id: UUID = field(default_factory=uuid4)
    session_id: UUID = field(default_factory=uuid4)
    question_id: UUID = field(default_factory=uuid4)
    answer_text: str = ""
    has_audio: bool = False
    word_count: int = 0
    duration_seconds: int | None = None


@dataclass(frozen=True)
class AnswerScored(DomainEvent):
    """
    Event raised when an answer is scored.
    
    Attributes:
        score_id: ID of the score
        answer_id: ID of the answer
        session_id: ID of the interview session
        category: Score category
        score_value: Numeric score value
        percentage: Score as percentage
    """
    score_id: UUID = field(default_factory=uuid4)
    answer_id: UUID = field(default_factory=uuid4)
    session_id: UUID = field(default_factory=uuid4)
    category: str | None = None
    score_value: float = 0.0
    percentage: str = ""


@dataclass(frozen=True)
class ReportGenerated(DomainEvent):
    """
    Event raised when an interview report is generated.
    
    Attributes:
        report_id: ID of the report
        session_id: ID of the interview session
        user_id: ID of the user
        overall_score: Overall interview score
        grade: Letter grade (A, B, C, D, F)
        is_passing: Whether the score is passing
    """
    report_id: UUID = field(default_factory=uuid4)
    session_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    overall_score: float = 0.0
    grade: str = ""
    is_passing: bool = False
