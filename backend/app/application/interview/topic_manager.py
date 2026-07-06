"""
Topic Manager - Component 5

Tracks interview topics, coverage, order, and progression.
Supports sequential, random, and adaptive ordering.
"""

from __future__ import annotations

import logging
import random
from typing import List, Optional

from .config import get_interview_config
from .exceptions import TopicsExhausted
from .models import Difficulty, InterviewSession, Topic

logger = logging.getLogger(__name__)


class TopicManager:
    """Manages topic state and navigation for an interview session."""

    def __init__(self, session: InterviewSession) -> None:
        self._config = get_interview_config()
        self._session = session

    # ------------------------------------------------------------------ #
    #  Navigation                                                          #
    # ------------------------------------------------------------------ #

    async def get_current_topic(self) -> Optional[Topic]:
        """Return the active topic or None if none started yet."""
        return self._session.current_topic

    async def get_next_topic(self) -> Topic:
        """
        Advance to the next incomplete topic and return it.

        Raises:
            TopicsExhausted: When no more topics are available.
        """
        topics = self._session.topics
        order = self._config.topic_order

        if order == "random":
            candidates = [t for t in topics if not t.is_completed and not t.is_skipped]
            if not candidates:
                raise TopicsExhausted(self._session.session_id)
            topic = random.choice(candidates)
            self._session.current_topic_index = topics.index(topic)
            logger.info("Next topic (random): %s", topic.display_name)
            return topic

        # sequential or adaptive: find the next incomplete one
        start = self._session.current_topic_index + 1
        for idx in range(start, len(topics)):
            t = topics[idx]
            if not t.is_completed and not t.is_skipped:
                self._session.current_topic_index = idx
                logger.info("Next topic (seq): %s", t.display_name)
                return t

        raise TopicsExhausted(self._session.session_id)

    async def mark_topic_complete(self, topic_name: Optional[str] = None) -> None:
        """Mark the current (or named) topic as complete."""
        topic = self._find_topic(topic_name)
        if topic:
            topic.is_completed = True
            self._session.stats.topics_completed += 1
            logger.info("Topic completed: %s", topic.display_name)

    async def skip_topic(self, topic_name: Optional[str] = None) -> None:
        """Mark the current (or named) topic as skipped."""
        topic = self._find_topic(topic_name)
        if topic:
            topic.is_skipped = True
            self._session.stats.topics_skipped += 1
            logger.info("Topic skipped: %s", topic.display_name)

    async def record_question_asked(self, topic_name: Optional[str] = None) -> None:
        """Increment question counter for the topic."""
        topic = self._find_topic(topic_name)
        if topic:
            topic.questions_asked += 1

    async def record_question_skipped(self, topic_name: Optional[str] = None) -> None:
        """Increment skipped counter for the topic."""
        topic = self._find_topic(topic_name)
        if topic:
            topic.questions_skipped += 1

    # ------------------------------------------------------------------ #
    #  Coverage & Stats                                                    #
    # ------------------------------------------------------------------ #

    def get_coverage_percentage(self) -> float:
        """Overall topic coverage 0–100 %."""
        if not self._session.topics:
            return 0.0
        completed = sum(1 for t in self._session.topics if t.is_completed)
        return round(completed / len(self._session.topics) * 100, 1)

    def get_remaining_topics(self) -> List[Topic]:
        """Topics that are neither completed nor skipped."""
        return [
            t for t in self._session.topics
            if not t.is_completed and not t.is_skipped
        ]

    def get_completed_topics(self) -> List[Topic]:
        """Already completed topics."""
        return [t for t in self._session.topics if t.is_completed]

    def get_skipped_topics(self) -> List[Topic]:
        """Skipped topics."""
        return [t for t in self._session.topics if t.is_skipped]

    def all_required_topics_covered(self) -> bool:
        """True when all required topics are completed."""
        return all(
            t.is_completed
            for t in self._session.topics
            if t.is_required
        )

    def summary(self) -> dict:
        """Return a plain-dict summary for metrics / events."""
        return {
            "total": len(self._session.topics),
            "completed": len(self.get_completed_topics()),
            "skipped": len(self.get_skipped_topics()),
            "remaining": len(self.get_remaining_topics()),
            "coverage_percent": self.get_coverage_percentage(),
            "required_covered": self.all_required_topics_covered(),
        }

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _find_topic(self, name: Optional[str]) -> Optional[Topic]:
        if name:
            for t in self._session.topics:
                if t.name == name:
                    return t
            return None
        return self._session.current_topic
