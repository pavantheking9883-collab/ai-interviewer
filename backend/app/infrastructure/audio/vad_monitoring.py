"""
Monitoring - Part 8

Collects and aggregates VAD metrics.
Provides insights into speech detection behavior.

Metrics:
  - Speech/silence duration
  - False positives/negatives
  - Latency percentiles
  - Segment statistics
"""

import asyncio
import logging
from dataclasses import dataclass, field
from collections import deque, defaultdict
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class VADMetrics:
    """VAD metrics for a stream."""

    stream_id: str
    total_frames: int = 0
    speech_frames: int = 0
    silence_frames: int = 0
    uncertain_frames: int = 0

    # Duration tracking (ms)
    total_speech_duration_ms: float = 0.0
    total_silence_duration_ms: float = 0.0
    total_processing_time_ms: float = 0.0

    # Segment statistics
    segments_produced: int = 0
    segment_durations: deque = field(default_factory=lambda: deque(maxlen=100))
    avg_segment_duration_ms: float = 0.0

    # Detection statistics
    false_positives: int = 0
    false_negatives: int = 0
    true_positives: int = 0
    true_negatives: int = 0

    # Latency (ms)
    latencies: deque = field(default_factory=lambda: deque(maxlen=1000))
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0

    def update_segment_duration(self, duration_ms: float) -> None:
        """Update segment duration metric."""
        self.segment_durations.append(duration_ms)
        if self.segment_durations:
            self.avg_segment_duration_ms = (
                sum(self.segment_durations) / len(self.segment_durations)
            )

    def record_latency(self, latency_ms: float) -> None:
        """Record processing latency."""
        self.latencies.append(latency_ms)
        if self.latencies:
            sorted_latencies = sorted(self.latencies)
            n = len(sorted_latencies)
            self.avg_latency_ms = sum(sorted_latencies) / n
            self.p95_latency_ms = sorted_latencies[int(n * 0.95)]
            self.p99_latency_ms = sorted_latencies[int(n * 0.99)]

    @property
    def speech_rate(self) -> float:
        """Get speech frame rate."""
        if self.total_frames == 0:
            return 0.0
        return self.speech_frames / self.total_frames

    @property
    def silence_rate(self) -> float:
        """Get silence frame rate."""
        if self.total_frames == 0:
            return 0.0
        return self.silence_frames / self.total_frames

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "stream_id": self.stream_id,
            "total_frames": self.total_frames,
            "speech_frames": self.speech_frames,
            "silence_frames": self.silence_frames,
            "uncertain_frames": self.uncertain_frames,
            "speech_rate": self.speech_rate,
            "silence_rate": self.silence_rate,
            "total_speech_duration_ms": self.total_speech_duration_ms,
            "total_silence_duration_ms": self.total_silence_duration_ms,
            "total_processing_time_ms": self.total_processing_time_ms,
            "segments_produced": self.segments_produced,
            "avg_segment_duration_ms": self.avg_segment_duration_ms,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives,
            "latency": {
                "avg_ms": self.avg_latency_ms,
                "p95_ms": self.p95_latency_ms,
                "p99_ms": self.p99_latency_ms,
            },
        }


class VADMetricsCollector:
    """
    Collects and aggregates VAD metrics across streams.
    Provides monitoring and diagnostics.
    """

    def __init__(self):
        """Initialize metrics collector."""
        self._metrics: Dict[str, VADMetrics] = {}
        self._lock = asyncio.Lock()
        logger.info("VADMetricsCollector initialized")

    async def get_or_create_stream_metrics(self, stream_id: str) -> VADMetrics:
        """Get or create metrics for a stream."""
        async with self._lock:
            if stream_id not in self._metrics:
                self._metrics[stream_id] = VADMetrics(stream_id=stream_id)
            return self._metrics[stream_id]

    async def record_frame(
        self,
        stream_id: str,
        state: str,  # "speech", "silence", "uncertain"
    ) -> None:
        """Record frame processing."""
        metrics = await self.get_or_create_stream_metrics(stream_id)
        async with self._lock:
            metrics.total_frames += 1
            if state == "speech":
                metrics.speech_frames += 1
            elif state == "silence":
                metrics.silence_frames += 1
            else:
                metrics.uncertain_frames += 1

    async def record_segment(
        self,
        stream_id: str,
        duration_ms: float,
    ) -> None:
        """Record segment completion."""
        metrics = await self.get_or_create_stream_metrics(stream_id)
        async with self._lock:
            metrics.segments_produced += 1
            metrics.update_segment_duration(duration_ms)

    async def record_latency(
        self,
        stream_id: str,
        latency_ms: float,
    ) -> None:
        """Record processing latency."""
        metrics = await self.get_or_create_stream_metrics(stream_id)
        async with self._lock:
            metrics.record_latency(latency_ms)

    async def record_false_positive(self, stream_id: str) -> None:
        """Record false positive."""
        metrics = await self.get_or_create_stream_metrics(stream_id)
        async with self._lock:
            metrics.false_positives += 1

    async def record_false_negative(self, stream_id: str) -> None:
        """Record false negative."""
        metrics = await self.get_or_create_stream_metrics(stream_id)
        async with self._lock:
            metrics.false_negatives += 1

    async def get_stream_metrics(self, stream_id: str) -> dict:
        """Get metrics for a stream."""
        metrics = await self.get_or_create_stream_metrics(stream_id)
        return metrics.to_dict()

    async def get_all_metrics(self) -> Dict[str, dict]:
        """Get metrics for all streams."""
        async with self._lock:
            return {
                stream_id: metrics.to_dict()
                for stream_id, metrics in self._metrics.items()
            }

    async def get_aggregate_metrics(self) -> dict:
        """Get aggregated metrics across all streams."""
        async with self._lock:
            if not self._metrics:
                return {"active_streams": 0}

            total_frames = sum(m.total_frames for m in self._metrics.values())
            total_speech_frames = sum(m.speech_frames for m in self._metrics.values())
            total_segments = sum(m.segments_produced for m in self._metrics.values())
            all_latencies = []

            for metrics in self._metrics.values():
                all_latencies.extend(metrics.latencies)

            avg_latency = (
                sum(all_latencies) / len(all_latencies)
                if all_latencies
                else 0.0
            )

            return {
                "active_streams": len(self._metrics),
                "total_frames": total_frames,
                "speech_rate": (
                    (total_speech_frames / total_frames)
                    if total_frames > 0
                    else 0.0
                ),
                "total_segments_produced": total_segments,
                "average_latency_ms": avg_latency,
                "streams": {
                    stream_id: {
                        "frames": m.total_frames,
                        "segments": m.segments_produced,
                    }
                    for stream_id, m in self._metrics.items()
                },
            }

    async def remove_stream_metrics(self, stream_id: str) -> None:
        """Remove metrics for a stream (cleanup)."""
        async with self._lock:
            if stream_id in self._metrics:
                del self._metrics[stream_id]

    async def clear(self) -> None:
        """Clear all metrics."""
        async with self._lock:
            self._metrics.clear()


# Global metrics collector
_metrics_collector: Optional[VADMetricsCollector] = None


def get_metrics_collector() -> VADMetricsCollector:
    """Get global metrics collector."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = VADMetricsCollector()
    return _metrics_collector
