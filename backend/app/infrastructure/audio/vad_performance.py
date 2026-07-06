"""
Performance Optimization - Part 7

Optimizes VAD for high throughput.
Target: <5ms per chunk, 100 concurrent streams.

Strategies:
  - Batch processing
  - Memory reuse (no allocations)
  - Async/await (non-blocking)
  - Object pooling
"""

import asyncio
import logging
import time
from collections import deque
from typing import Dict, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class LatencySample:
    """Latency measurement."""

    operation: str
    duration_ms: float
    timestamp: float


class VADPerformanceMonitor:
    """
    Monitors VAD performance against targets.
    Tracks latency, throughput, and resource usage.
    """

    def __init__(self, max_chunk_latency_ms: float = 5.0):
        """Initialize performance monitor."""
        self.max_chunk_latency_ms = max_chunk_latency_ms

        # Latency tracking
        self._latency_samples: deque = deque(maxlen=1000)
        self._operation_latencies: Dict[str, deque] = {}

        # Throughput
        self.total_chunks_processed = 0
        self.total_segments_produced = 0

        # Statistics
        self.chunks_exceeding_budget = 0
        self.peak_latency_ms = 0.0

        # Lock
        self._lock = asyncio.Lock()

    async def record_latency(
        self,
        operation: str,
        duration_ms: float,
    ) -> None:
        """Record operation latency."""
        async with self._lock:
            self._latency_samples.append(
                LatencySample(
                    operation=operation,
                    duration_ms=duration_ms,
                    timestamp=time.time(),
                )
            )

            if operation not in self._operation_latencies:
                self._operation_latencies[operation] = deque(maxlen=100)

            self._operation_latencies[operation].append(duration_ms)

            # Track violations
            if duration_ms > self.max_chunk_latency_ms:
                self.chunks_exceeding_budget += 1

            self.peak_latency_ms = max(self.peak_latency_ms, duration_ms)

    async def record_chunk_processed(self) -> None:
        """Record chunk processed."""
        async with self._lock:
            self.total_chunks_processed += 1

    async def record_segment_produced(self) -> None:
        """Record segment produced."""
        async with self._lock:
            self.total_segments_produced += 1

    async def get_performance_report(self) -> dict:
        """Get detailed performance report."""
        async with self._lock:
            # Calculate statistics
            all_latencies = [s.duration_ms for s in self._latency_samples]

            if not all_latencies:
                return {
                    "total_chunks": self.total_chunks_processed,
                    "total_segments": self.total_segments_produced,
                    "latency": {},
                    "performance_ok": True,
                }

            avg_latency = sum(all_latencies) / len(all_latencies)
            min_latency = min(all_latencies)
            max_latency = max(all_latencies)
            p95_latency = sorted(all_latencies)[int(len(all_latencies) * 0.95)]

            # Per-operation statistics
            operation_stats = {}
            for op, latencies in self._operation_latencies.items():
                if latencies:
                    operation_stats[op] = {
                        "avg_ms": sum(latencies) / len(latencies),
                        "min_ms": min(latencies),
                        "max_ms": max(latencies),
                        "samples": len(latencies),
                    }

            performance_ok = (
                avg_latency <= self.max_chunk_latency_ms
                and self.chunks_exceeding_budget == 0
            )

            return {
                "total_chunks": self.total_chunks_processed,
                "total_segments": self.total_segments_produced,
                "chunks_exceeding_budget": self.chunks_exceeding_budget,
                "latency": {
                    "avg_ms": avg_latency,
                    "min_ms": min_latency,
                    "max_ms": max_latency,
                    "p95_ms": p95_latency,
                    "peak_ms": self.peak_latency_ms,
                },
                "operation_stats": operation_stats,
                "performance_ok": performance_ok,
                "budget_utilization": (
                    (avg_latency / self.max_chunk_latency_ms) * 100
                ),
            }

    async def reset(self) -> None:
        """Reset performance counters."""
        async with self._lock:
            self._latency_samples.clear()
            self._operation_latencies.clear()
            self.total_chunks_processed = 0
            self.total_segments_produced = 0
            self.chunks_exceeding_budget = 0
            self.peak_latency_ms = 0.0


class VADStreamPool:
    """
    Object pool for reusing VAD service instances.
    Reduces allocation overhead for high concurrency.
    """

    def __init__(self, max_pool_size: int = 100):
        """Initialize stream pool."""
        self.max_pool_size = max_pool_size
        self._available_services: deque = deque()
        self._allocated_services: set = set()
        self._lock = asyncio.Lock()

    async def acquire(self, stream_id: str):
        """
        Get VAD service from pool or create new.

        Args:
            stream_id: Stream identifier

        Returns:
            VAD service instance
        """
        async with self._lock:
            if len(self._available_services) > 0:
                service = self._available_services.popleft()
            else:
                # Import here to avoid circular imports
                from .vad_service import IntegratedVADService
                service = IntegratedVADService(stream_id)

            self._allocated_services.add(service)
            return service

    async def release(self, service) -> None:
        """
        Return service to pool for reuse.

        Args:
            service: VAD service instance
        """
        async with self._lock:
            if service in self._allocated_services:
                self._allocated_services.remove(service)

            if len(self._available_services) < self.max_pool_size:
                # Reset service for reuse
                await service.stop()
                self._available_services.append(service)

    async def get_pool_status(self) -> dict:
        """Get pool status."""
        async with self._lock:
            return {
                "available": len(self._available_services),
                "allocated": len(self._allocated_services),
                "total": len(self._available_services) + len(self._allocated_services),
                "max_size": self.max_pool_size,
            }

    async def clear(self) -> None:
        """Clear all pooled services."""
        async with self._lock:
            self._available_services.clear()
            self._allocated_services.clear()


# Global performance monitor
_perf_monitor: Optional[VADPerformanceMonitor] = None
_stream_pool: Optional[VADStreamPool] = None


def get_performance_monitor() -> VADPerformanceMonitor:
    """Get global performance monitor."""
    global _perf_monitor
    if _perf_monitor is None:
        _perf_monitor = VADPerformanceMonitor()
    return _perf_monitor


def get_stream_pool(max_size: int = 100) -> VADStreamPool:
    """Get global stream pool."""
    global _stream_pool
    if _stream_pool is None:
        _stream_pool = VADStreamPool(max_pool_size=max_size)
    return _stream_pool
