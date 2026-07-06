"""
Interview Conversation Memory - Component 7

Stores full Q&A history, detects skills, and prunes the rolling
window when it exceeds the configured limit.

Also maintains lightweight summaries so the Context Builder can
inject concise history into the LLM prompt without hitting token limits.
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Deque, Dict, List, Optional, Set

from .config import get_interview_config
from .models import Difficulty, QAPair

logger = logging.getLogger(__name__)


@dataclass
class SkillSignal:
    """A skill detected (or found weak) during the interview."""
    skill: str
    signal: str  # "strong" | "weak" | "mentioned"
    topic: str
    detected_at: datetime = field(default_factory=datetime.now)


class InterviewMemory:
    """
    Maintains the conversation history for one interview session.

    Features
    ────────
    • Rolling window capped at `max_pairs`.
    • Topic-level summaries generated when the window is pruned.
    • Skill signals (strong / weak) tracked across all answers.
    • Token-budget estimation so the Context Builder can trim safely.
    """

    APPROX_CHARS_PER_TOKEN = 4

    def __init__(self, max_pairs: Optional[int] = None) -> None:
        cfg = get_interview_config()
        self._max_pairs: int = max_pairs or cfg.max_memory_pairs
        self._summary_threshold: int = cfg.memory_summary_threshold
        self._pairs: Deque[QAPair] = deque(maxlen=self._max_pairs)
        self._skill_signals: List[SkillSignal] = []
        self._topic_summaries: Dict[str, str] = {}
        self._pruned_count: int = 0

    # ------------------------------------------------------------------ #
    #  Storing                                                             #
    # ------------------------------------------------------------------ #

    def add_pair(self, qa: QAPair) -> None:
        """Append a Q&A pair and trigger pruning when necessary."""
        self._pairs.append(qa)
        if len(self._pairs) >= self._summary_threshold:
            self._prune_and_summarise()
        logger.debug(
            "Memory: added pair (topic=%s, followups=%d, pairs=%d)",
            qa.topic, qa.follow_up_count, len(self._pairs),
        )

    def record_skill(
        self,
        skill: str,
        signal: str,
        topic: str,
    ) -> None:
        """Store a detected skill signal."""
        self._skill_signals.append(SkillSignal(skill=skill, signal=signal, topic=topic))

    # ------------------------------------------------------------------ #
    #  Retrieval                                                           #
    # ------------------------------------------------------------------ #

    def get_all_pairs(self) -> List[QAPair]:
        return list(self._pairs)

    def get_last_n_pairs(self, n: int) -> List[QAPair]:
        pairs = list(self._pairs)
        return pairs[-n:] if n < len(pairs) else pairs

    def get_last_pair(self) -> Optional[QAPair]:
        return self._pairs[-1] if self._pairs else None

    def get_pairs_for_topic(self, topic: str) -> List[QAPair]:
        return [p for p in self._pairs if p.topic == topic]

    def get_strong_skills(self) -> List[str]:
        return [s.skill for s in self._skill_signals if s.signal == "strong"]

    def get_weak_skills(self) -> List[str]:
        return [s.skill for s in self._skill_signals if s.signal == "weak"]

    def get_topic_summaries(self) -> Dict[str, str]:
        return dict(self._topic_summaries)

    # ------------------------------------------------------------------ #
    #  Context building helpers                                            #
    # ------------------------------------------------------------------ #

    def build_conversation_snippet(self, max_pairs: int = 6) -> str:
        """
        Return the last N pairs formatted as a plain-text snippet
        suitable for LLM context injection.
        """
        lines: List[str] = []
        for qa in self.get_last_n_pairs(max_pairs):
            lines.append(f"INTERVIEWER: {qa.question}")
            lines.append(f"CANDIDATE:   {qa.answer}")
        return "\n".join(lines)

    def estimate_tokens(self, max_pairs: int = 6) -> int:
        """Rough token estimate for the conversation snippet."""
        snippet = self.build_conversation_snippet(max_pairs)
        return len(snippet) // self.APPROX_CHARS_PER_TOKEN

    # ------------------------------------------------------------------ #
    #  Stats                                                               #
    # ------------------------------------------------------------------ #

    def stats(self) -> dict:
        topics_seen: Set[str] = {p.topic for p in self._pairs}
        return {
            "total_pairs": len(self._pairs) + self._pruned_count,
            "active_pairs": len(self._pairs),
            "pruned_pairs": self._pruned_count,
            "topics_seen": sorted(topics_seen),
            "strong_skills": self.get_strong_skills(),
            "weak_skills": self.get_weak_skills(),
            "topic_summaries": list(self._topic_summaries.keys()),
        }

    def clear(self) -> None:
        self._pairs.clear()
        self._skill_signals.clear()
        self._topic_summaries.clear()
        self._pruned_count = 0

    # ------------------------------------------------------------------ #
    #  Pruning / summarising                                               #
    # ------------------------------------------------------------------ #

    def _prune_and_summarise(self) -> None:
        """
        Summarise the oldest 30 % of pairs into a topic summary string
        and remove them from the rolling window.
        """
        prune_count = max(1, len(self._pairs) // 3)
        removed: List[QAPair] = []
        for _ in range(prune_count):
            if self._pairs:
                removed.append(self._pairs.popleft())

        self._pruned_count += len(removed)

        # Group removed pairs by topic
        by_topic: Dict[str, List[QAPair]] = {}
        for qa in removed:
            by_topic.setdefault(qa.topic, []).append(qa)

        for topic, pairs in by_topic.items():
            summary_lines = [
                f"Q: {qa.question[:120]}  A: {qa.answer[:200]}"
                for qa in pairs
            ]
            existing = self._topic_summaries.get(topic, "")
            separator = "\n" if existing else ""
            self._topic_summaries[topic] = (
                existing + separator + "\n".join(summary_lines)
            )

        logger.debug(
            "Memory pruned: removed %d pairs, summaries for topics: %s",
            len(removed),
            list(by_topic.keys()),
        )
