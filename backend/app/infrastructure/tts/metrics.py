"""
TTS Metrics Collector - Component 8

Collects comprehensive metrics for TTS operations.
Tracks latency, throughput, cache performance, and success rates.

Metrics:
  - Generation latency (first audio, total)
  - Streaming latency (per chunk)
  - Cache hit ratio
  - Characters synthesized
  - Audio duration
  - Success/failure rates
  - Throughput
  - Percentiles (P50, P95, P99)
  - Per-session and aggregate metrics
"""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from typing import Deque, Dict, Optional

from .models import TTSMetrics

logger = logging.getLogger(__name__)


class TTSMetricsCollector:
    """
    Collects and aggregates TTS metrics.
    
    Provides per-session and aggregate metrics tracking.
    Uses rolling windows for percentile calculations.
    """

    def __init__(self, window_size: int = 1000):
        """
        Initialize metrics collector.
        
        Args:
            window_size: Size of rolling window for latency tracking
        """
        self._window_size = window_size
        
        # Per-session metrics
        self._session_metrics: Dict[str, TTSMetrics] = {}
        
        # Global rolling windows for percentiles
        self._first_audio_latencies: Deque[float] = deque(maxlen=window_size)
        self._chunk_latencies: Deque[float] = deque(maxlen=window_size)
        self._total_generation_times: Deque[float] = deque(maxlen=window_size)
        
        # Global counters
        self._total_requests = 0
        self._total_successful = 0
        self._total_failed = 0
        self._total_cached = 0
        self._total_characters = 0
        self._total_audio_duration = 0.0
        self._total_audio_bytes = 0
        
        # Cache metrics
        self._cache_hits = 0
        self._cache_misses = 0
        
        # Thread safety
        self._lock = asyncio.Lock()

    async def get_or_create_session_metrics(self, session_id: str) -> TTSMetrics:
        """Get or create metrics for a session."""
        async with self._lock:
            if session_id not in self._session_metrics:
                self._session_metrics[session_id] = TTSMetrics(session_id=session_id)
            return self._session_metrics[session_id]

    async def record_request_start(self, session_id: str) -> None:
        """Record start of synthesis request."""
        metrics = await self.get_or_create_session_metrics(session_id)
        async with self._lock:
            metrics.requests_total += 1
            self._total_requests += 1

    async def record_request_success(
        self,
        session_id: str,
        first_audio_latency_ms: float,
        total_generation_ms: float,
        characters: int,
        audio_duration_seconds: float,
        audio_size_bytes: int,
        cached: bool = False,
    ) -> None:
        """Record successful synthesis request."""
        metrics = await self.get_or_create_session_metrics(session_id)
        
        async with self._lock:
            metrics.requests_successful += 1
            self._total_successful += 1
            
            if cached:
                metrics.requests_cached += 1
                self._total_cached += 1
            
            # Latency tracking
            metrics.first_audio_latency_ms.append(first_audio_latency_ms)
            metrics.total_generation_time_ms.append(total_generation_ms)
            
            self._first_audio_latencies.append(first_audio_latency_ms)
            self._total_generation_times.append(total_generation_ms)
            
            # Audio metrics
            metrics.characters_synthesized += characters
            metrics.audio_duration_seconds += audio_duration_seconds
            metrics.audio_size_bytes += audio_size_bytes
            
            self._total_characters += characters
            self._total_audio_duration += audio_duration_seconds
            self._total_audio_bytes += audio_size_bytes

    async def record_request_failure(self, session_id: str) -> None:
        """Record failed synthesis request."""
        metrics = await self.get_or_create_session_metrics(session_id)
        async with self._lock:
            metrics.requests_failed += 1
            self._total_failed += 1

    async def record_chunk_latency(self, session_id: str, latency_ms: float) -> None:
        """Record streaming chunk latency."""
        metrics = await self.get_or_create_session_metrics(session_id)
        async with self._lock:
            metrics.chunk_latency_ms.append(latency_ms)
            self._chunk_latencies.append(latency_ms)

    async def record_cache_hit(self, session_id: str) -> None:
        """Record cache hit."""
        metrics = await self.get_or_create_session_metrics(session_id)
        async with self._lock:
            metrics.cache_hits += 1
            self._cache_hits += 1

    async def record_cache_miss(self, session_id: str) -> None:
        """Record cache miss."""
        metrics = await self.get_or_create_session_metrics(session_id)
        async with self._lock:
            metrics.cache_misses += 1
            self._cache_misses += 1

    async def get_session_metrics(self, session_id: str) -> Optional[TTSMetrics]:
        """Get metrics for a specific session."""
        async with self._lock:
            return self._session_metrics.get(session_id)

    async def get_aggregate_metrics(self) -> dict:
        """
        Get aggregate metrics across all sessions.
        
        Returns:
            Dictionary with aggregate metrics
        """
        async with self._lock:
            # Calculate percentiles
            p50_first_audio = self._calculate_percentile(list(self._first_audio_latencies), 50)
            p95_first_audio = self._calculate_percentile(list(self._first_audio_latencies), 95)
            p99_first_audio = self._calculate_percentile(list(self._first_audio_latencies), 99)
            
            p50_chunk = self._calculate_percentile(list(self._chunk_latencies), 50)
            p95_chunk = self._calculate_percentile(list(self._chunk_latencies), 95)
            p99_chunk = self._calculate_percentile(list(self._chunk_latencies), 99)
            
            # Calculate averages
            avg_first_audio = (
                sum(self._first_audio_latencies) / len(self._first_audio_latencies)
                if self._first_audio_latencies else 0.0
            )
            
            avg_chunk = (
                sum(self._chunk_latencies) / len(self._chunk_latencies)
                if self._chunk_latencies else 0.0
            )
            
            avg_generation = (
                sum(self._total_generation_times) / len(self._total_generation_times)
                if self._total_generation_times else 0.0
            )
            
            # Calculate rates
            success_rate = (
                (self._total_successful / self._total_requests * 100)
                if self._total_requests > 0 else 0.0
            )
            
            cache_hit_rate = (
                (self._cache_hits / (self._cache_hits + self._cache_misses) * 100)
                if (self._cache_hits + self._cache_misses) > 0 else 0.0
            )
            
            return {
                "requests": {
                    "total": self._total_requests,
                    "successful": self._total_successful,
                    "failed": self._total_failed,
                    "cached": self._total_cached,
                    "success_rate": round(success_rate, 1),
                },
                "latency": {
                    "first_audio": {
                        "avg_ms": round(avg_first_audio, 2),
                        "p50_ms": round(p50_first_audio, 2),
                        "p95_ms": round(p95_first_audio, 2),
                        "p99_ms": round(p99_first_audio, 2),
                    },
                    "chunk": {
                        "avg_ms": round(avg_chunk, 2),
                        "p50_ms": round(p50_chunk, 2),
                        "p95_ms": round(p95_chunk, 2),
                        "p99_ms": round(p99_chunk, 2),
                    },
                    "total_generation": {
                        "avg_ms": round(avg_generation, 2),
                    },
                },
                "audio": {
                    "total_characters": self._total_characters,
                    "total_duration_seconds": round(self._total_audio_duration, 2),
                    "total_size_mb": round(self._total_audio_bytes / 1024 / 1024, 2),
                },
                "cache": {
                    "hits": self._cache_hits,
                    "misses": self._cache_misses,
                    "hit_rate": round(cache_hit_rate, 1),
                },
                "active_sessions": len(self._session_metrics),
            }

    def _calculate_percentile(self, values: list[float], percentile: int) -> float:
        """Calculate percentile from list of values."""
        if not values:
            return 0.0
        
        sorted_values = sorted(values)
        index = int(len(sorted_values) * (percentile / 100))
        index = min(index, len(sorted_values) - 1)
        
        return sorted_values[index]

    async def clear_session_metrics(self, session_id: str) -> None:
        """Clear metrics for a completed session."""
        async with self._lock:
            self._session_metrics.pop(session_id, None)

    async def reset_metrics(self) -> None:
        """Reset all metrics (useful for testing)."""
        async with self._lock:
            self._session_metrics.clear()
            self._first_audio_latencies.clear()
            self._chunk_latencies.clear()
            self._total_generation_times.clear()
            
            self._total_requests = 0
            self._total_successful = 0
            self._total_failed = 0
            self._total_cached = 0
            self._total_characters = 0
            self._total_audio_duration = 0.0
            self._total_audio_bytes = 0
            self._cache_hits = 0
            self._cache_misses = 0

    async def get_summary(self) -> dict:
        """Get complete metrics summary."""
        aggregate = await self.get_aggregate_metrics()
        
        async with self._lock:
            sessions = [
                {
                    "session_id": session_id,
                    "metrics": metrics.to_dict(),
                }
                for session_id, metrics in list(self._session_metrics.items())[:10]
            ]
        
        return {
            "aggregate": aggregate,
            "recent_sessions": sessions,
        }


# Global metrics collector singleton
_metrics_collector: Optional[TTSMetricsCollector] = None


def get_metrics_collector() -> TTSMetricsCollector:
    """Get global metrics collector singleton."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = TTSMetricsCollector()
    return _metrics_collector


def reset_metrics_collector() -> None:
    """Reset metrics collector (useful for testing)."""
    global _metrics_collector
    _metrics_collector = None
