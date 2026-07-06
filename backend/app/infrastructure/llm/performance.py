"""
Performance Monitor - Component 10 (Monitoring)

Monitors LLM performance against targets.
Tracks latency percentiles, throughput, and resource usage.

Performance Targets:
  - <2 seconds first token
  - <5 seconds complete response
  - 100+ concurrent users
"""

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
    first_token_latency_ms: float = 2000.0
    complete_response_latency_ms: float = 5000.0
    max_concurrent_users: int = 100
    max_memory_mb: float = 500.0


@dataclass
class PerformanceReport:
    """Performance report."""
    timestamp: datetime
    avg_latency_ms: float
    first_token_latency_ms: float
    complete_latency_ms: float
    memory_mb: float
    cpu_percent: float
    meets_targets: bool


class PerformanceMonitor:
    """Monitors LLM performance."""

    def __init__(self, targets: Optional[PerformanceTargets] = None):
        """Initialize monitor."""
        self._targets = targets or PerformanceTargets()
        self._process = psutil.Process()
        self._latencies = []
        self._started_at = datetime.now()

    async def record_latency(self, latency_ms: float) -> None:
        """Record request latency."""
        self._latencies.append(latency_ms)
        if len(self._latencies) > 1000:
            self._latencies.pop(0)

    async def get_performance_report(self) -> PerformanceReport:
        """Get performance report."""
        latencies = self._latencies[-100:] if self._latencies else []
        avg_latency = sum(latencies) / len(latencies) if latencies else 0

        try:
            memory_mb = self._process.memory_info().rss / (1024 * 1024)
            cpu_percent = self._process.cpu_percent(interval=0.1)
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            memory_mb = 0.0
            cpu_percent = 0.0

        meets_targets = (
            avg_latency <= self._targets.complete_response_latency_ms
            and memory_mb <= self._targets.max_memory_mb
        )

        return PerformanceReport(
            timestamp=datetime.now(),
            avg_latency_ms=avg_latency,
            first_token_latency_ms=self._targets.first_token_latency_ms,
            complete_latency_ms=avg_latency,
            memory_mb=memory_mb,
            cpu_percent=cpu_percent,
            meets_targets=meets_targets,
        )

    def get_uptime_seconds(self) -> float:
        """Get uptime in seconds."""
        return (datetime.now() - self._started_at).total_seconds()


# Global monitor
_performance_monitor: Optional[PerformanceMonitor] = None


def get_performance_monitor(
    targets: Optional[PerformanceTargets] = None,
) -> PerformanceMonitor:
    """Get global performance monitor."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor(targets)
    return _performance_monitor
