"""
Metrics Collection - Component 8

Collects and aggregates STT metrics.
Tracks latency, confidence, throughput, and errors.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from collections import deque, defaultdict
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class STTMetrics:
    """STT metrics for a stream."""

    stream_id: str
    total_recognitions: int = 0
    successful_recognitions: int = 0
    failed_recognitions: int = 0

    # Latency (ms)
    latencies: deque = field(default_factory=lambda: deque(maxlen=1000))
    avg_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0

    # Confidence
    avg_confidence: float = 0.0
    min_confidence: float = 1.0
    max_confidence: float = 0.0

    # Content
    total_words: int = 0
    total_characters: int = 0
    avg_words_per_segment: float = 0.0

    # Error tracking
    error_counts: Dict[str, int] = field(default_factory=dict)

    def update_latency(self, latency_ms: float) -> None:
        """Update latency metrics."""
        self.latencies.append(latency_ms)
        if self.latencies:
            sorted_lat = sorted(self.latencies)
            n = len(sorted_lat)
            self.avg_latency_ms = sum(sorted_lat) / n
            self.p50_latency_ms = sorted_lat[n // 2]
            self.p95_latency_ms = sorted_lat[int(n * 0.95)]
            self.p99_latency_ms = sorted_lat[int(n * 0.99)]

    def update_confidence(self, confidence: float) -> None:
        """Update confidence metrics."""
        self.min_confidence = min(self.min_confidence, confidence)
        self.max_confidence = max(self.max_confidence, confidence)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "stream_id": self.stream_id,
            "total_recognitions": self.total_recognitions,
            "successful_recognitions": self.successful_recognitions,
            "failed_recognitions": self.failed_recognitions,
            "latency": {
                "avg_ms": self.avg_latency_ms,
                "p50_ms": self.p50_latency_ms,
                "p95_ms": self.p95_latency_ms,
                "p99_ms": self.p99_latency_ms,
            },
            "confidence": {
                "avg": self.avg_confidence,
                "min": self.min_confidence,
                "max": self.max_confidence,
            },
            "content": {
                "total_words": self.total_words,
                "total_characters": self.total_characters,
                "avg_words_per_segment": self.avg_words_per_segment,
            },
        }


class STTMetricsCollector:
    """Collects and aggregates STT metrics."""

    def __init__(self):
        """Initialize collector."""
        self._metrics: Dict[str, STTMetrics] = {}
        self._lock = asyncio.Lock()

    async def get_or_create_metrics(self, stream_id: str) -> STTMetrics:
        """Get or create metrics for stream."""
        async with self._lock:
            if stream_id not in self._metrics:
                self._metrics[stream_id] = STTMetrics(stream_id=stream_id)
            return self._metrics[stream_id]

    async def record_recognition(
        self,
        stream_id: str,
        duration_ms: float,
        processing_time_ms: float,
        confidence: float,
        word_count: int,
    ) -> None:
        """Record successful recognition."""
        metrics = await self.get_or_create_metrics(stream_id)
        async with self._lock:
            metrics.total_recognitions += 1
            metrics.successful_recognitions += 1
            metrics.update_latency(processing_time_ms)
            metrics.update_confidence(confidence)
            metrics.total_words += word_count
            metrics.avg_confidence = (
                metrics.avg_confidence * 0.95 + confidence * 0.05
            )

    async def record_error(
        self,
        stream_id: str,
        error_code: str,
    ) -> None:
        """Record recognition error."""
        metrics = await self.get_or_create_metrics(stream_id)
        async with self._lock:
            metrics.total_recognitions += 1
            metrics.failed_recognitions += 1
            metrics.error_counts[error_code] = (
                metrics.error_counts.get(error_code, 0) + 1
            )

    async def get_stream_metrics(self, stream_id: str) -> dict:
        """Get metrics for a stream."""
        metrics = await self.get_or_create_metrics(stream_id)
        return metrics.to_dict()

    async def get_aggregate_metrics(self) -> dict:
        """Get aggregated metrics across all streams."""
        async with self._lock:
            if not self._metrics:
                return {"active_streams": 0}

            total_recognitions = sum(m.total_recognitions for m in self._metrics.values())
            total_successful = sum(m.successful_recognitions for m in self._metrics.values())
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
                "total_recognitions": total_recognitions,
                "successful_rate": (
                    (total_successful / total_recognitions)
                    if total_recognitions > 0
                    else 0.0
                ),
                "average_latency_ms": avg_latency,
            }


# Global metrics collector
_metrics_collector: Optional[STTMetricsCollector] = None


def get_metrics_collector() -> STTMetricsCollector:
    """Get global metrics collector."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = STTMetricsCollector()
    return _metrics_collector
