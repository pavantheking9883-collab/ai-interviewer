"""
Performance Monitor - Component 10

Monitors STT performance against targets.
Tracks latency, throughput, and resource usage.

Performance Targets:
  - <500ms for 5-second audio
  - Average <300ms
  - P95 <700ms
  - 100+ concurrent users
  - <2GB memory
"""

import asyncio
import logging
import time
import psutil
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class PerformanceTargets:
    """Performance targets."""
    
    max_latency_ms: float = 500.0
    avg_latency_ms: float = 300.0
    p95_latency_ms: float = 700.0
    max_memory_mb: float = 2048.0
    max_concurrent_users: int = 100


@dataclass
class PerformanceReport:
    """Performance report."""
    
    timestamp: datetime
    latency_ms: float
    memory_mb: float
    cpu_percent: float
    meets_latency_target: bool
    meets_memory_target: bool
    active_streams: int


class PerformanceMonitor:
    """Monitors STT performance."""

    def __init__(self, targets: Optional[PerformanceTargets] = None):
        """Initialize monitor."""
        self._targets = targets or PerformanceTargets()
        self._lock = asyncio.Lock()
        self._process = psutil.Process()
        self._latencies = []
        self._started_at = datetime.now()

    async def record_latency(self, latency_ms: float) -> bool:
        """
        Record latency and check against targets.

        Returns:
            True if within targets, False otherwise
        """
        async with self._lock:
            self._latencies.append(latency_ms)
            
            # Keep only last 1000 samples
            if len(self._latencies) > 1000:
                self._latencies.pop(0)

            # Check against max target
            if latency_ms > self._targets.max_latency_ms:
                logger.warning(
                    f"Latency exceeded max target: {latency_ms:.0f}ms "
                    f"> {self._targets.max_latency_ms:.0f}ms"
                )
                return False

            return True

    async def check_memory(self) -> bool:
        """Check memory usage against target."""
        try:
            memory_mb = self._process.memory_info().rss / (1024 * 1024)
            
            if memory_mb > self._targets.max_memory_mb:
                logger.warning(
                    f"Memory exceeded target: {memory_mb:.0f}MB "
                    f"> {self._targets.max_memory_mb:.0f}MB"
                )
                return False

            return True
        except Exception as e:
            logger.error(f"Error checking memory: {e}")
            return True

    async def get_performance_report(
        self,
        active_streams: int = 0,
    ) -> PerformanceReport:
        """Get performance report."""
        async with self._lock:
            latencies = self._latencies[-100:] if self._latencies else []
            avg_latency = (
                sum(latencies) / len(latencies)
                if latencies
                else 0.0
            )

            try:
                memory_mb = self._process.memory_info().rss / (1024 * 1024)
                cpu_percent = self._process.cpu_percent(interval=0.1)
            except Exception as e:
                logger.error(f"Error getting system stats: {e}")
                memory_mb = 0.0
                cpu_percent = 0.0

            meets_latency = avg_latency <= self._targets.avg_latency_ms
            meets_memory = memory_mb <= self._targets.max_memory_mb

            return PerformanceReport(
                timestamp=datetime.now(),
                latency_ms=avg_latency,
                memory_mb=memory_mb,
                cpu_percent=cpu_percent,
                meets_latency_target=meets_latency,
                meets_memory_target=meets_memory,
                active_streams=active_streams,
            )

    async def get_latency_percentiles(self) -> dict:
        """Get latency percentiles."""
        async with self._lock:
            if not self._latencies:
                return {
                    "p50": 0.0,
                    "p95": 0.0,
                    "p99": 0.0,
                    "avg": 0.0,
                    "min": 0.0,
                    "max": 0.0,
                }

            sorted_latencies = sorted(self._latencies)
            n = len(sorted_latencies)

            return {
                "p50": sorted_latencies[n // 2],
                "p95": sorted_latencies[int(n * 0.95)],
                "p99": sorted_latencies[int(n * 0.99)],
                "avg": sum(sorted_latencies) / n,
                "min": sorted_latencies[0],
                "max": sorted_latencies[-1],
            }

    def get_uptime_seconds(self) -> float:
        """Get uptime in seconds."""
        return (datetime.now() - self._started_at).total_seconds()


# Global performance monitor
_performance_monitor: Optional[PerformanceMonitor] = None


def get_performance_monitor(
    targets: Optional[PerformanceTargets] = None,
) -> PerformanceMonitor:
    """Get global performance monitor."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor(targets)
    return _performance_monitor
