"""
Interview Metrics Collection - Component 11

Tracks all interview orchestration metrics:
  - Questions asked / answered / skipped
  - Topics completed / skipped
  - Average answer duration
  - Average LLM latency
  - Average STT latency
  - Interruptions
  - Silence duration
  - Follow-ups
  - Conversation length
  - Completion percentage
"""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class InterviewMetrics:
    """Metrics for a single interview session."""

    session_id: str

    # Questions
    questions_asked: int = 0
    questions_answered: int = 0
    questions_skipped: int = 0
    follow_ups_asked: int = 0

    # Topics
    topics_completed: int = 0
    topics_skipped: int = 0

    # Durations (seconds)
    total_answer_duration: float = 0.0
    total_silence_duration: float = 0.0
    avg_answer_duration: float = 0.0

    # Latencies (ms) – rolling window
    llm_latencies: Deque[float] = field(default_factory=lambda: deque(maxlen=100))
    stt_latencies: Deque[float] = field(default_factory=lambda: deque(maxlen=100))
    orchestration_latencies: Deque[float] = field(default_factory=lambda: deque(maxlen=100))

    avg_llm_latency_ms: float = 0.0
    avg_stt_latency_ms: float = 0.0
    avg_orchestration_latency_ms: float = 0.0

    # Interruptions
    interruption_count: int = 0

    # Overall
    completion_percentage: float = 0.0
    conversation_length_tokens: int = 0

    def update_answer_duration(self, duration_seconds: float) -> None:
        """Record an answer duration and recompute average."""
        self.total_answer_duration += duration_seconds
        answered = max(1, self.questions_answered)
        self.avg_answer_duration = self.total_answer_duration / answered

    def update_llm_latency(self, latency_ms: float) -> None:
        """Record LLM latency and recompute average."""
        self.llm_latencies.append(latency_ms)
        self.avg_llm_latency_ms = sum(self.llm_latencies) / max(1, len(self.llm_latencies))

    def update_stt_latency(self, latency_ms: float) -> None:
        """Record STT latency and recompute average."""
        self.stt_latencies.append(latency_ms)
        self.avg_stt_latency_ms = sum(self.stt_latencies) / max(1, len(self.stt_latencies))

    def update_orchestration_latency(self, latency_ms: float) -> None:
        """Record orchestration latency and recompute average."""
        self.orchestration_latencies.append(latency_ms)
        self.avg_orchestration_latency_ms = (
            sum(self.orchestration_latencies) / max(1, len(self.orchestration_latencies))
        )

    def to_dict(self) -> dict:
        """Export as plain dict."""
        return {
            "session_id": self.session_id,
            "questions": {
                "asked": self.questions_asked,
                "answered": self.questions_answered,
                "skipped": self.questions_skipped,
                "follow_ups": self.follow_ups_asked,
            },
            "topics": {
                "completed": self.topics_completed,
                "skipped": self.topics_skipped,
            },
            "durations": {
                "total_answer_seconds": self.total_answer_duration,
                "total_silence_seconds": self.total_silence_duration,
                "avg_answer_seconds": self.avg_answer_duration,
            },
            "latencies": {
                "avg_llm_ms": self.avg_llm_latency_ms,
                "avg_stt_ms": self.avg_stt_latency_ms,
                "avg_orchestration_ms": self.avg_orchestration_latency_ms,
            },
            "interruptions": self.interruption_count,
            "completion_percentage": self.completion_percentage,
            "conversation_tokens": self.conversation_length_tokens,
        }


class InterviewMetricsCollector:
    """Global collector managing metrics for all active interview sessions."""

    def __init__(self) -> None:
        self._metrics: Dict[str, InterviewMetrics] = {}
        self._lock = asyncio.Lock()

    async def get_or_create(self, session_id: str) -> InterviewMetrics:
        """Return existing metrics or create new ones."""
        async with self._lock:
            if session_id not in self._metrics:
                self._metrics[session_id] = InterviewMetrics(session_id=session_id)
            return self._metrics[session_id]

    async def get_metrics(self, session_id: str) -> Optional[InterviewMetrics]:
        """Retrieve metrics for a session (None if not found)."""
        async with self._lock:
            return self._metrics.get(session_id)

    async def record_question_asked(self, session_id: str) -> None:
        """Increment questions_asked counter."""
        m = await self.get_or_create(session_id)
        m.questions_asked += 1

    async def record_question_answered(self, session_id: str, duration_seconds: float) -> None:
        """Increment questions_answered and update answer duration."""
        m = await self.get_or_create(session_id)
        m.questions_answered += 1
        m.update_answer_duration(duration_seconds)

    async def record_question_skipped(self, session_id: str) -> None:
        """Increment questions_skipped counter."""
        m = await self.get_or_create(session_id)
        m.questions_skipped += 1

    async def record_followup_asked(self, session_id: str) -> None:
        """Increment follow_ups_asked counter."""
        m = await self.get_or_create(session_id)
        m.follow_ups_asked += 1

    async def record_topic_completed(self, session_id: str) -> None:
        """Increment topics_completed counter."""
        m = await self.get_or_create(session_id)
        m.topics_completed += 1

    async def record_topic_skipped(self, session_id: str) -> None:
        """Increment topics_skipped counter."""
        m = await self.get_or_create(session_id)
        m.topics_skipped += 1

    async def record_silence(self, session_id: str, seconds: float) -> None:
        """Add to total silence duration."""
        m = await self.get_or_create(session_id)
        m.total_silence_duration += seconds

    async def record_interruption(self, session_id: str) -> None:
        """Increment interruption counter."""
        m = await self.get_or_create(session_id)
        m.interruption_count += 1

    async def record_llm_latency(self, session_id: str, latency_ms: float) -> None:
        """Record LLM call latency."""
        m = await self.get_or_create(session_id)
        m.update_llm_latency(latency_ms)

    async def record_stt_latency(self, session_id: str, latency_ms: float) -> None:
        """Record STT latency."""
        m = await self.get_or_create(session_id)
        m.update_stt_latency(latency_ms)

    async def record_orchestration_latency(self, session_id: str, latency_ms: float) -> None:
        """Record orchestration decision latency."""
        m = await self.get_or_create(session_id)
        m.update_orchestration_latency(latency_ms)

    async def update_completion(self, session_id: str, percentage: float) -> None:
        """Update completion percentage."""
        m = await self.get_or_create(session_id)
        m.completion_percentage = round(percentage, 1)

    async def get_aggregate_metrics(self) -> dict:
        """Return aggregated metrics across all sessions."""
        async with self._lock:
            if not self._metrics:
                return {"active_sessions": 0}

            total_q = sum(m.questions_asked for m in self._metrics.values())
            total_answered = sum(m.questions_answered for m in self._metrics.values())
            avg_duration = (
                sum(m.avg_answer_duration for m in self._metrics.values())
                / len(self._metrics)
            )

            return {
                "active_sessions": len(self._metrics),
                "total_questions_asked": total_q,
                "total_questions_answered": total_answered,
                "avg_answer_duration": round(avg_duration, 1),
                "avg_completion": round(
                    sum(m.completion_percentage for m in self._metrics.values())
                    / len(self._metrics),
                    1,
                ),
            }

    async def clear_session(self, session_id: str) -> None:
        """Remove metrics for a completed session."""
        async with self._lock:
            self._metrics.pop(session_id, None)


# Global collector singleton
_metrics_collector: Optional[InterviewMetricsCollector] = None


def get_metrics_collector() -> InterviewMetricsCollector:
    """Return the global metrics collector."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = InterviewMetricsCollector()
    return _metrics_collector
