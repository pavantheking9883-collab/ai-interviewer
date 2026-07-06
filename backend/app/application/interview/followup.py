"""
Follow-up Generator - Component 9

Generates follow-up requests when an answer is incomplete, evasive,
contradictory, or needs deeper exploration.

Rules:
  • Only generate when decision engine returns ASK_FOLLOWUP.
  • Respect the per-question follow-up limit.
  • Each follow-up type has a clear prompt template.
  • Templates are data – not hardcoded logic.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional

from .config import get_interview_config
from .exceptions import MaxFollowUpsReached
from .models import Decision, InterviewDecision, QAPair

logger = logging.getLogger(__name__)


class FollowUpType(str, Enum):
    INCOMPLETE = "incomplete"
    CONTRADICTION = "contradiction"
    NEED_EXAMPLE = "need_example"
    NEED_DEPTH = "need_depth"
    NEED_CLARIFICATION = "need_clarification"
    SILENCE = "silence"
    EVASION = "evasion"


# ---------------------------------------------------------------------------
# Follow-up prompt templates  (placeholders: {answer}, {question}, {topic})
# ---------------------------------------------------------------------------
_TEMPLATES: Dict[FollowUpType, str] = {
    FollowUpType.INCOMPLETE: (
        "Could you expand on that? Your answer touched on {topic} but "
        "I'd like to hear more about how you approached it."
    ),
    FollowUpType.CONTRADICTION: (
        "Earlier you mentioned one thing, but now it sounds like something different. "
        "Could you clarify your position on {topic}?"
    ),
    FollowUpType.NEED_EXAMPLE: (
        "That's a good overview. Can you walk me through a specific example or "
        "project where you applied this in {topic}?"
    ),
    FollowUpType.NEED_DEPTH: (
        "Interesting – can you go deeper? How exactly did you handle the "
        "technical details in {topic}?"
    ),
    FollowUpType.NEED_CLARIFICATION: (
        "Just to make sure I understood correctly – when you said that, "
        "did you mean in the context of {topic}?"
    ),
    FollowUpType.SILENCE: (
        "Take your time. When you're ready, could you share your thoughts on {topic}?"
    ),
    FollowUpType.EVASION: (
        "I'd like to hear your specific experience rather than the theory. "
        "Could you give a concrete example related to {topic}?"
    ),
}


@dataclass
class FollowUpRequest:
    """A generated follow-up prompt."""

    follow_up_type: FollowUpType
    text: str
    sequence: int          # 1-based follow-up number for this question
    based_on_decision: InterviewDecision
    metadata: dict = None

    def __post_init__(self) -> None:
        if self.metadata is None:
            self.metadata = {}


class FollowUpGenerator:
    """Generates contextual follow-up prompts."""

    def __init__(self) -> None:
        self._config = get_interview_config()

    def generate(
        self,
        *,
        decision: Decision,
        last_qa: Optional[QAPair],
        follow_up_count: int,
        topic_name: str = "this topic",
    ) -> FollowUpRequest:
        """
        Generate the next follow-up request.

        Args:
            decision:        Decision returned by DecisionEngine.
            last_qa:         The Q&A pair being followed up on.
            follow_up_count: How many follow-ups have already been asked.
            topic_name:      Display name for the current topic.

        Returns:
            FollowUpRequest with the text to be spoken.

        Raises:
            MaxFollowUpsReached: When limit already reached.
        """
        max_fu = self._config.max_followups_per_question
        if follow_up_count >= max_fu:
            raise MaxFollowUpsReached(
                session_id="",
                max_followups=max_fu,
            )

        fu_type = self._infer_type(decision, last_qa)
        template = _TEMPLATES[fu_type]
        text = template.format(
            topic=topic_name,
            question=last_qa.question if last_qa else "",
            answer=last_qa.answer[:200] if last_qa else "",
        )

        logger.debug(
            "Follow-up #%d generated (type=%s)", follow_up_count + 1, fu_type.value
        )

        return FollowUpRequest(
            follow_up_type=fu_type,
            text=text,
            sequence=follow_up_count + 1,
            based_on_decision=decision.decision_type,
        )

    # ------------------------------------------------------------------ #
    #  Private                                                             #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _infer_type(decision: Decision, last_qa: Optional[QAPair]) -> FollowUpType:
        """Pick follow-up type from decision metadata and answer analysis."""
        reason = decision.reason.lower()

        if "silence" in reason:
            return FollowUpType.SILENCE
        if "evasiv" in reason:
            return FollowUpType.EVASION
        if "short" in reason or "incomplete" in reason:
            # Prefer asking for an example on second follow-up
            if last_qa and last_qa.follow_up_count >= 1:
                return FollowUpType.NEED_EXAMPLE
            return FollowUpType.INCOMPLETE
        if "contradict" in reason:
            return FollowUpType.CONTRADICTION
        # Default
        return FollowUpType.NEED_DEPTH
