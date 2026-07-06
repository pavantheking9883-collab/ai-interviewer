"""
Evaluation Trigger Engine - Component 10

Decides WHEN an evaluation should occur.
Does NOT perform evaluation or scoring – that belongs to a future phase.

Supported strategies (configured via INTERVIEW_EVAL_STRATEGY):
  per_answer  – trigger after every answer
  per_topic   – trigger when a topic is marked complete
  end_only    – trigger only at interview completion
  before_next – trigger just before switching topics
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

from .config import get_interview_config
from .models import EvaluationTriggerType, InterviewSession, QAPair, Topic

logger = logging.getLogger(__name__)


class EvaluationEvent(str, Enum):
    """Specific event that caused an evaluation trigger."""
    ANSWER_RECEIVED = "answer_received"
    TOPIC_COMPLETED = "topic_completed"
    BEFORE_TOPIC_CHANGE = "before_topic_change"
    INTERVIEW_COMPLETED = "interview_completed"


@dataclass
class EvaluationTriggerResult:
    """Result returned to the orchestrator."""

    should_trigger: bool
    event: Optional[EvaluationEvent] = None
    session_id: str = ""
    topic_name: str = ""
    qa_pair_id: str = ""
    triggered_at: datetime = None

    def __post_init__(self) -> None:
        if self.triggered_at is None:
            self.triggered_at = datetime.now()

    def to_dict(self) -> dict:
        return {
            "should_trigger": self.should_trigger,
            "event": self.event.value if self.event else None,
            "session_id": self.session_id,
            "topic_name": self.topic_name,
            "triggered_at": self.triggered_at.isoformat(),
        }


class EvaluationTrigger:
    """
    Decides whether evaluation should be triggered for a given event.
    Purely decision logic; no external calls.
    """

    def __init__(self) -> None:
        self._config = get_interview_config()
        self._strategy = EvaluationTriggerType(self._config.evaluation_strategy)

    @property
    def strategy(self) -> EvaluationTriggerType:
        return self._strategy

    def check_after_answer(
        self,
        session: InterviewSession,
        qa_pair: QAPair,
    ) -> EvaluationTriggerResult:
        """Call this immediately after an answer is received."""
        should = self._strategy in (
            EvaluationTriggerType.AFTER_ANSWER,
        )
        return EvaluationTriggerResult(
            should_trigger=should,
            event=EvaluationEvent.ANSWER_RECEIVED if should else None,
            session_id=session.session_id,
            topic_name=qa_pair.topic,
            qa_pair_id=qa_pair.pair_id,
        )

    def check_after_topic(
        self,
        session: InterviewSession,
        topic: Topic,
    ) -> EvaluationTriggerResult:
        """Call this when a topic is marked complete."""
        should = self._strategy in (
            EvaluationTriggerType.AFTER_TOPIC,
        )
        return EvaluationTriggerResult(
            should_trigger=should,
            event=EvaluationEvent.TOPIC_COMPLETED if should else None,
            session_id=session.session_id,
            topic_name=topic.name,
        )

    def check_before_topic_change(
        self,
        session: InterviewSession,
        current_topic: Topic,
    ) -> EvaluationTriggerResult:
        """Call this just before the orchestrator switches topics."""
        should = self._strategy in (
            EvaluationTriggerType.BEFORE_NEXT_TOPIC,
        )
        return EvaluationTriggerResult(
            should_trigger=should,
            event=EvaluationEvent.BEFORE_TOPIC_CHANGE if should else None,
            session_id=session.session_id,
            topic_name=current_topic.name,
        )

    def check_at_completion(
        self,
        session: InterviewSession,
    ) -> EvaluationTriggerResult:
        """Always triggers – every strategy evaluates at interview end."""
        return EvaluationTriggerResult(
            should_trigger=True,
            event=EvaluationEvent.INTERVIEW_COMPLETED,
            session_id=session.session_id,
        )
