"""
Interview Orchestration Models - Component 2

Data models for Interview Orchestration Layer.
All models are dataclasses with full type safety.

Models:
  - InterviewSession: Complete session data
  - InterviewState: State enum
  - InterviewDecision: Decision enum
  - Decision: Decision with metadata
  - Topic: Interview topic
  - Difficulty: Difficulty level
  - QAPair: Question-answer pair
  - InterviewStats: Interview statistics
  - InterviewContext: Complete context
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
import uuid


# ─────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────

class InterviewState(str, Enum):
    """Interview lifecycle states."""
    CREATED = "created"
    INITIALIZING = "initializing"
    WAITING_FOR_CANDIDATE = "waiting_for_candidate"
    ASKING_QUESTION = "asking_question"
    LISTENING = "listening"
    PROCESSING = "processing"
    FOLLOW_UP = "follow_up"
    NEXT_TOPIC = "next_topic"
    EVALUATING = "evaluating"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class InterviewDecision(str, Enum):
    """Possible interview decisions."""
    ASK_FOLLOWUP = "ask_followup"
    ASK_NEW_QUESTION = "ask_new_question"
    REPEAT_QUESTION = "repeat_question"
    CLARIFY = "clarify"
    MOVE_TOPIC = "move_topic"
    END_INTERVIEW = "end_interview"
    FAIL = "fail"


class Difficulty(str, Enum):
    """Difficulty levels."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"

    @staticmethod
    def numeric(level: "Difficulty") -> int:
        """Get numeric value."""
        return {
            Difficulty.EASY: 1,
            Difficulty.MEDIUM: 2,
            Difficulty.HARD: 3,
            Difficulty.EXPERT: 4,
        }[level]


class InterviewType(str, Enum):
    """Types of interview."""
    TECHNICAL = "technical"
    HR = "hr"
    BEHAVIORAL = "behavioral"
    SYSTEM_DESIGN = "system_design"
    CODING = "coding"


class EvaluationTriggerType(str, Enum):
    """When to trigger evaluation."""
    AFTER_ANSWER = "after_answer"
    AFTER_TOPIC = "after_topic"
    END_ONLY = "end_only"
    BEFORE_NEXT_TOPIC = "before_next_topic"


# ─────────────────────────────────────────────
# Core Models
# ─────────────────────────────────────────────

@dataclass
class Topic:
    """Single interview topic."""

    topic_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    display_name: str = ""
    questions_asked: int = 0
    questions_skipped: int = 0
    is_completed: bool = False
    is_skipped: bool = False
    is_required: bool = False
    weight: float = 1.0  # Weightage in overall assessment
    difficulty: Difficulty = Difficulty.MEDIUM
    time_spent_seconds: float = 0.0

    def coverage_percentage(self, total_questions: int) -> float:
        """Calculate topic coverage."""
        if total_questions == 0:
            return 0.0
        return min(100.0, (self.questions_asked / total_questions) * 100)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "topic_id": self.topic_id,
            "name": self.name,
            "display_name": self.display_name,
            "questions_asked": self.questions_asked,
            "is_completed": self.is_completed,
            "is_skipped": self.is_skipped,
            "is_required": self.is_required,
            "time_spent_seconds": self.time_spent_seconds,
        }


@dataclass
class QAPair:
    """Question-answer pair in conversation."""

    pair_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    question: str = ""
    answer: str = ""
    topic: str = ""
    difficulty: Difficulty = Difficulty.MEDIUM
    timestamp: datetime = field(default_factory=datetime.now)
    follow_up_count: int = 0
    answer_duration_seconds: float = 0.0
    answer_quality: float = 0.0  # 0.0-1.0, updated by evaluation
    skills_detected: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "pair_id": self.pair_id,
            "question": self.question,
            "answer": self.answer,
            "topic": self.topic,
            "difficulty": self.difficulty.value,
            "follow_up_count": self.follow_up_count,
            "answer_duration_seconds": self.answer_duration_seconds,
        }


@dataclass
class InterviewStats:
    """Interview statistics."""

    total_questions: int = 0
    questions_answered: int = 0
    follow_ups_asked: int = 0
    topics_completed: int = 0
    topics_skipped: int = 0
    total_answer_duration_seconds: float = 0.0
    total_silence_seconds: float = 0.0
    interruption_count: int = 0
    avg_answer_duration: float = 0.0
    avg_llm_latency_ms: float = 0.0
    avg_stt_latency_ms: float = 0.0
    completion_percentage: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "total_questions": self.total_questions,
            "questions_answered": self.questions_answered,
            "follow_ups_asked": self.follow_ups_asked,
            "topics_completed": self.topics_completed,
            "topics_skipped": self.topics_skipped,
            "avg_answer_duration": self.avg_answer_duration,
            "completion_percentage": self.completion_percentage,
        }


@dataclass
class Decision:
    """Interview decision with metadata."""

    decision_type: InterviewDecision
    reason: str = ""
    confidence: float = 1.0
    next_action: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "decision_type": self.decision_type.value,
            "reason": self.reason,
            "confidence": self.confidence,
            "next_action": self.next_action,
            "metadata": self.metadata,
        }


@dataclass
class CandidateProfile:
    """Candidate profile for interview."""

    candidate_id: str
    name: str
    level: str = "mid"  # junior, mid, senior, lead
    target_role: str = ""
    skills: List[str] = field(default_factory=list)
    experience_years: int = 0
    resume_summary: Optional[str] = None
    jd_summary: Optional[str] = None


@dataclass
class InterviewSession:
    """Complete interview session."""

    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    candidate: Optional[CandidateProfile] = None
    interview_type: InterviewType = InterviewType.TECHNICAL
    state: InterviewState = InterviewState.CREATED
    difficulty: Difficulty = Difficulty.MEDIUM

    # Timing
    started_at: Optional[datetime] = None
    paused_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_minutes: int = 60
    elapsed_seconds: float = 0.0

    # Topics
    topics: List[Topic] = field(default_factory=list)
    current_topic_index: int = 0

    # Questions
    current_question: Optional[str] = None
    current_question_number: int = 0
    current_followup_count: int = 0

    # State history
    state_history: List[Dict[str, Any]] = field(default_factory=list)

    # Statistics
    stats: InterviewStats = field(default_factory=InterviewStats)

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def is_active(self) -> bool:
        """Check if interview is active."""
        return self.state not in [
            InterviewState.COMPLETED,
            InterviewState.CANCELLED,
            InterviewState.FAILED,
        ]

    @property
    def current_topic(self) -> Optional[Topic]:
        """Get current topic."""
        if self.topics and 0 <= self.current_topic_index < len(self.topics):
            return self.topics[self.current_topic_index]
        return None

    @property
    def remaining_minutes(self) -> float:
        """Get remaining interview time."""
        return max(0, self.duration_minutes - (self.elapsed_seconds / 60))

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "state": self.state.value,
            "interview_type": self.interview_type.value,
            "difficulty": self.difficulty.value,
            "elapsed_seconds": self.elapsed_seconds,
            "remaining_minutes": self.remaining_minutes,
            "current_question_number": self.current_question_number,
            "stats": self.stats.to_dict(),
        }


@dataclass
class InterviewContext:
    """Complete context for orchestration decisions."""

    session: InterviewSession
    conversation_history: List[QAPair] = field(default_factory=list)
    current_transcript: str = ""
    llm_response: str = ""
    current_decision: Optional[Decision] = None


@dataclass
class InterviewResponse:
    """Structured response to Phase 12 (TTS)."""

    response_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    text: str = ""  # Text to speak
    action: str = ""  # ask_question, ask_followup, end_interview, etc.
    decision: Optional[Decision] = None
    state: Optional[InterviewState] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "response_id": self.response_id,
            "session_id": self.session_id,
            "text": self.text,
            "action": self.action,
            "state": self.state.value if self.state else None,
            "decision": self.decision.to_dict() if self.decision else None,
        }
