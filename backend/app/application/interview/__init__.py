"""
Interview Orchestration Layer - Phase 11

Main entry point for the interview orchestration package.
Exports all components for clean imports.

Usage:
    from app.application.interview import (
        InterviewService,
        InterviewSession,
        InterviewState,
        InterviewConfig,
    )
"""

# Configuration
from .config import InterviewConfig

# Core Models
from .models import (
    CandidateProfile,
    Decision,
    Difficulty,
    EvaluationTriggerType,
    InterviewContext,
    InterviewDecision,
    InterviewResponse,
    InterviewSession,
    InterviewState,
    InterviewStats,
    InterviewType,
    QAPair,
    Topic,
)

# Exceptions
from .exceptions import (
    InterviewException,
    InterviewTimeout,
    InvalidStateTransition,
    MaxFollowUpsReached,
    SessionAlreadyActive,
    SessionNotFound,
    TopicsExhausted,
)

# Components
from .context_builder import ContextBuilder, LLMContextPayload
from .decision_engine import DecisionEngine, DecisionInput
from .difficulty_engine import DifficultyEngine
from .evaluation_trigger import EvaluationEvent, EvaluationTriggerManager
from .events import InterviewEvent, InterviewEventBus, InterviewEventType, get_event_bus
from .followup import FollowUpEngine, FollowUpType
from .memory import InterviewMemory, SkillSignal
from .metrics import InterviewMetrics, InterviewMetricsCollector, get_metrics_collector
from .performance import PerformanceMonitor, PerformanceSnapshot, get_performance_monitor
from .question_engine import QuestionAction, QuestionEngine, QuestionEngineResult
from .session_manager import SessionManager
from .state_machine import InterviewStateMachine, StateTransition
from .topic_manager import TopicManager

# Main Service
from .interview_service import InterviewService

__all__ = [
    # Configuration
    "InterviewConfig",
    # Models
    "CandidateProfile",
    "Decision",
    "Difficulty",
    "EvaluationTriggerType",
    "InterviewContext",
    "InterviewDecision",
    "InterviewResponse",
    "InterviewSession",
    "InterviewState",
    "InterviewStats",
    "InterviewType",
    "QAPair",
    "Topic",
    # Exceptions
    "InterviewException",
    "InterviewTimeout",
    "InvalidStateTransition",
    "MaxFollowUpsReached",
    "SessionAlreadyActive",
    "SessionNotFound",
    "TopicsExhausted",
    # Components
    "ContextBuilder",
    "DecisionEngine",
    "DecisionInput",
    "DifficultyEngine",
    "EvaluationEvent",
    "EvaluationTriggerManager",
    "FollowUpEngine",
    "FollowUpType",
    "InterviewMemory",
    "LLMContextPayload",
    "QuestionAction",
    "QuestionEngine",
    "QuestionEngineResult",
    "SessionManager",
    "SkillSignal",
    "StateTransition",
    "InterviewStateMachine",
    "TopicManager",
    # Metrics & Performance
    "InterviewMetrics",
    "InterviewMetricsCollector",
    "get_metrics_collector",
    "PerformanceMonitor",
    "PerformanceSnapshot",
    "get_performance_monitor",
    # Events
    "InterviewEvent",
    "InterviewEventBus",
    "InterviewEventType",
    "get_event_bus",
    # Main Service
    "InterviewService",
]
