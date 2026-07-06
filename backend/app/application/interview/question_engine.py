"""
Question Engine - Component 3

Determines WHEN questions should be asked and what type of
question action is required.  Produces typed QuestionActions –
never touches any API.

Responsibilities:
  - when_to_ask_first_question
  - when_to_ask_follow_up
  - when_to_skip
  - when_candidate_avoided_answer
  - when_clarification_required
  - when_to_move_next_topic
  - when_interview_complete
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .config import get_interview_config
from .models import InterviewSession, InterviewState, QAPair

logger = logging.getLogger(__name__)


class QuestionAction(str, Enum):
    """Typed outcomes from the Question Engine."""
    ASK_FIRST = "ask_first"
    ASK_NEXT = "ask_next"
    ASK_FOLLOWUP = "ask_followup"
    CLARIFY = "clarify"
    SKIP = "skip"
    MOVE_TOPIC = "move_topic"
    END_INTERVIEW = "end_interview"
    WAIT = "wait"


@dataclass
class QuestionEngineResult:
    """Result of a question engine evaluation."""
    action: QuestionAction
    reason: str = ""
    metadata: dict = None

    def __post_init__(self) -> None:
        if self.metadata is None:
            self.metadata = {}


class QuestionEngine:
    """
    Decides what kind of question action is required at each step
    based purely on session state and conversation context.
    """

    def __init__(self) -> None:
        self._config = get_interview_config()

    async def evaluate(
        self,
        session: InterviewSession,
        last_qa: Optional[QAPair] = None,
        silence_seconds: float = 0.0,
        follow_up_count: int = 0,
    ) -> QuestionEngineResult:
        """
        Evaluate current interview state and return the appropriate action.

        Args:
            session:          Current interview session.
            last_qa:          Most recent QA pair (None if first question).
            silence_seconds:  Seconds of silence since last answer.
            follow_up_count:  Follow-ups asked for the current question.

        Returns:
            QuestionEngineResult with action and reason.
        """

        # ── 1. First question ─────────────────────────────────────────────
        if session.state == InterviewState.WAITING_FOR_CANDIDATE:
            return QuestionEngineResult(
                action=QuestionAction.ASK_FIRST,
                reason="Interview just started",
            )

        # ── 2. Interview complete ──────────────────────────────────────────
        if self._interview_should_end(session):
            return QuestionEngineResult(
                action=QuestionAction.END_INTERVIEW,
                reason="Time or question budget exhausted",
            )

        # ── 3. Prolonged silence → re-ask or skip ─────────────────────────
        if silence_seconds >= self._config.silence_timeout_seconds:
            if follow_up_count < self._config.max_followups_per_question:
                return QuestionEngineResult(
                    action=QuestionAction.ASK_FOLLOWUP,
                    reason=f"Silence for {silence_seconds:.0f}s – prompting candidate",
                    metadata={"silence_seconds": silence_seconds},
                )
            return QuestionEngineResult(
                action=QuestionAction.SKIP,
                reason="Candidate silent – skipping question",
            )

        # ── 4. Candidate avoided / answer too short ────────────────────────
        if last_qa and self._answer_avoided(last_qa):
            if follow_up_count < self._config.max_followups_per_question:
                return QuestionEngineResult(
                    action=QuestionAction.ASK_FOLLOWUP,
                    reason="Answer appears evasive or incomplete",
                )
            return QuestionEngineResult(
                action=QuestionAction.SKIP,
                reason="Candidate consistently avoided answer",
            )

        # ── 5. Max follow-ups reached ──────────────────────────────────────
        if follow_up_count >= self._config.max_followups_per_question:
            return QuestionEngineResult(
                action=QuestionAction.ASK_NEXT,
                reason="Max follow-ups reached – moving to next question",
            )

        # ── 6. Current topic exhausted ─────────────────────────────────────
        if session.current_topic:
            q_asked = session.current_topic.questions_asked
            if q_asked >= self._config.max_questions_per_topic:
                return QuestionEngineResult(
                    action=QuestionAction.MOVE_TOPIC,
                    reason=f"Topic {session.current_topic.display_name!r} fully covered",
                )

        # ── 7. Standard next question ─────────────────────────────────────
        return QuestionEngineResult(
            action=QuestionAction.ASK_NEXT,
            reason="Proceeding to next question",
        )

    # ------------------------------------------------------------------ #
    #  Predicates                                                          #
    # ------------------------------------------------------------------ #

    def should_ask_followup(
        self,
        session: InterviewSession,
        last_qa: Optional[QAPair],
        follow_up_count: int,
    ) -> bool:
        """Quick predicate used by the orchestrator."""
        if follow_up_count >= self._config.max_followups_per_question:
            return False
        if last_qa is None:
            return False
        return self._answer_avoided(last_qa)

    def should_move_topic(self, session: InterviewSession) -> bool:
        """True when the current topic has consumed its question budget."""
        topic = session.current_topic
        if topic is None:
            return True
        return topic.questions_asked >= self._config.max_questions_per_topic

    def should_end_interview(self, session: InterviewSession) -> bool:
        """True when the interview should be wrapped up."""
        return self._interview_should_end(session)

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    def _interview_should_end(self, session: InterviewSession) -> bool:
        time_up = session.remaining_minutes <= 0
        q_exhausted = session.current_question_number >= self._config.max_questions
        topics_done = all(t.is_completed or t.is_skipped for t in session.topics)
        return time_up or q_exhausted or topics_done

    @staticmethod
    def _answer_avoided(qa: QAPair) -> bool:
        """Heuristic: answer is very short or contains avoidance signals."""
        words = len(qa.answer.split())
        return words < 5
