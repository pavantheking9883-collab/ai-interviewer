"""
Interview Decision Engine - Component 4

Analyses the current interview context and produces a typed Decision.
Pure business logic – never calls any external API directly.

Decision priority order:
  1. Time / questions exhausted              → END_INTERVIEW
  2. Max follow-ups reached on this question → ASK_NEW_QUESTION
  3. Answer is incomplete / evasive          → ASK_FOLLOWUP
  4. Candidate shows confusion               → CLARIFY
  5. Answer repeats previous                 → REPEAT_QUESTION
  6. Topic exhausted                         → MOVE_TOPIC
  7. Otherwise                               → ASK_NEW_QUESTION
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import List, Optional

from .config import get_interview_config
from .models import (
    Decision,
    Difficulty,
    InterviewContext,
    InterviewDecision,
    InterviewSession,
    QAPair,
)

logger = logging.getLogger(__name__)

# ── cheap heuristic patterns ────────────────────────────────────────────────
_INCOMPLETE_PATTERNS: List[re.Pattern] = [
    re.compile(r"\bi (don'?t|do not) (know|understand|remember)\b", re.I),
    re.compile(r"\bnot sure\b", re.I),
    re.compile(r"\bmaybe\b|\bperhaps\b|\bpossibly\b", re.I),
    re.compile(r"\bi (haven'?t|have not) (done|used|worked)\b", re.I),
    re.compile(r"\bskip\b|\bpass\b|\bnext question\b", re.I),
]

_CONFUSION_PATTERNS: List[re.Pattern] = [
    re.compile(r"\bcan you (repeat|rephrase|clarify|explain)\b", re.I),
    re.compile(r"\bwhat (do you|did you) mean\b", re.I),
    re.compile(r"\bi (am|'m) (confused|not sure what)\b", re.I),
    re.compile(r"\bsorry\W+(can|could) you\b", re.I),
]

_EVASION_PATTERNS: List[re.Pattern] = [
    re.compile(r"\bthat'?s? (a )?(good|interesting) question\b", re.I),
    re.compile(r"\bit (depends|varies)\b", re.I),
    re.compile(r"\btheoretically\b", re.I),
    re.compile(r"\bin general terms\b", re.I),
]


def _matches_any(text: str, patterns: List[re.Pattern]) -> bool:
    return any(p.search(text) for p in patterns)


def _word_count(text: str) -> int:
    return len(text.split())


@dataclass
class DecisionInput:
    """All inputs the Decision Engine needs."""

    transcript: str
    llm_response: str
    session: InterviewSession
    history: List[QAPair] = field(default_factory=list)
    current_followup_count: int = 0
    current_topic_questions_asked: int = 0


class DecisionEngine:
    """
    Pure-logic decision engine.
    Produces an InterviewDecision without calling any external service.
    """

    def __init__(self) -> None:
        self._config = get_interview_config()

    async def decide(self, inp: DecisionInput) -> Decision:
        """
        Analyse the input and return the appropriate Decision.

        Args:
            inp: All context needed to make a decision.

        Returns:
            Decision with type, reason, confidence, and next_action.
        """
        session = inp.session
        transcript = inp.transcript.strip()

        # ── 1. Time / question budget exhausted ─────────────────────────────
        if self._is_interview_complete(session):
            return Decision(
                decision_type=InterviewDecision.END_INTERVIEW,
                reason="Time or question budget exhausted",
                confidence=1.0,
                next_action="end_interview",
            )

        # ── 2. Max follow-ups reached ────────────────────────────────────────
        if inp.current_followup_count >= self._config.max_followups_per_question:
            return Decision(
                decision_type=InterviewDecision.ASK_NEW_QUESTION,
                reason=f"Max follow-ups ({self._config.max_followups_per_question}) reached",
                confidence=0.95,
                next_action="ask_new_question",
            )

        # ── 3. Candidate confused / asked for clarification ──────────────────
        if _matches_any(transcript, _CONFUSION_PATTERNS):
            return Decision(
                decision_type=InterviewDecision.CLARIFY,
                reason="Candidate asked for clarification",
                confidence=0.9,
                next_action="clarify_question",
            )

        # ── 4. Answer is incomplete or evasive ───────────────────────────────
        is_short = _word_count(transcript) < self._config.min_answer_length_words
        is_incomplete = _matches_any(transcript, _INCOMPLETE_PATTERNS)
        is_evasive = _matches_any(transcript, _EVASION_PATTERNS)

        if is_short or is_incomplete or is_evasive:
            reason_parts = []
            if is_short:
                reason_parts.append(f"very short ({_word_count(transcript)} words)")
            if is_incomplete:
                reason_parts.append("answer seems incomplete")
            if is_evasive:
                reason_parts.append("answer appears evasive")

            return Decision(
                decision_type=InterviewDecision.ASK_FOLLOWUP,
                reason="; ".join(reason_parts),
                confidence=0.85,
                next_action="ask_followup",
                metadata={"word_count": _word_count(transcript)},
            )

        # ── 5. Duplicate answer (repeat of recent response) ──────────────────
        if self._is_duplicate_answer(transcript, inp.history):
            return Decision(
                decision_type=InterviewDecision.REPEAT_QUESTION,
                reason="Answer appears to repeat a previous response",
                confidence=0.7,
                next_action="repeat_question",
            )

        # ── 6. Topic questions exhausted ─────────────────────────────────────
        if inp.current_topic_questions_asked >= self._config.max_questions_per_topic:
            return Decision(
                decision_type=InterviewDecision.MOVE_TOPIC,
                reason=f"Reached max questions for topic ({self._config.max_questions_per_topic})",
                confidence=0.95,
                next_action="move_to_next_topic",
            )

        # ── 7. Default: move to next question in same topic ──────────────────
        return Decision(
            decision_type=InterviewDecision.ASK_NEW_QUESTION,
            reason="Answer complete – proceed to next question",
            confidence=0.8,
            next_action="ask_new_question",
        )

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    def _is_interview_complete(self, session: InterviewSession) -> bool:
        """True if time or question budget is exhausted."""
        time_up = session.remaining_minutes <= 0
        questions_up = session.current_question_number >= self._config.max_questions
        all_topics_done = all(
            t.is_completed or t.is_skipped for t in session.topics
        )
        return time_up or questions_up or all_topics_done

    @staticmethod
    def _is_duplicate_answer(transcript: str, history: List[QAPair]) -> bool:
        """Check if the transcript closely mirrors a recent answer."""
        if len(history) < 2:
            return False
        # Compare against last 3 answers
        recent_answers = [qa.answer for qa in history[-3:]]
        t_words = set(transcript.lower().split())
        for ans in recent_answers:
            a_words = set(ans.lower().split())
            if not t_words or not a_words:
                continue
            overlap = len(t_words & a_words) / max(len(t_words), len(a_words))
            if overlap > 0.85:
                return True
        return False
