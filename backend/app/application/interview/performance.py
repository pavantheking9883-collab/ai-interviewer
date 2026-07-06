"""
Performance Monitoring - Component 12

Monitors orchestration performance:
  - Orchestration latency (target <20ms)
  - Memory usage per session
  - CPU usage
  - Active sessions count
  - Performance alerts
"""

from __future__ import annotations

import asyncio
import logging
import psutil
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Optional

from .config import InterviewConfig

logger = logging.getLogger(__name__)


@dataclass
class PerformanceSnapshot:
    """Point-in-time performance metrics."""

    timestamp: float
    active_sessions: int
    memory_mb: float
    cpu_percent: float
    avg_orchestration_latency_ms: float
    p95_orchestration_latency_ms: float
    p99_orchestration_latency_ms: float


class PerformanceMonitor:
    """
    Monitors orchestration performance in real-time.
    
    Target: <20ms average orchestration latency.
    Alerts if latency exceeds threshold or memory spikes.
    """

    def __init__(self, config: Optional[InterviewConfig] = None) -> None:
        self.config = config or InterviewConfig()
        self._process = psutil.Process()
        
        # Rolling window of orchestration latencies (last 1000 samples)
        self._latencies: Deque[float] = deque(maxlen=1000)
        
        # Snapshots for historical tracking
        self._snapshots: Deque[PerformanceSnapshot] = deque(maxlen=100)
        
        self._lock = asyncio.Lock()
        
        # Alert thresholds
        self.latency_warning_ms = 20.0
        self.latency_critical_ms = 50.0
        self.memory_warning_mb = 500.0
        self.memory_critical_mb = 1000.0

    async def record_orchestration_latency(self, latency_ms: float) -> None:
        """Record a single orchestration operation latency."""
        async with self._lock:
            self._latencies.append(latency_ms)
            
            # Alert if exceeds threshold
            if latency_ms > self.latency_critical_ms:
                logger.error(
                    f"CRITICAL: Orchestration latency {latency_ms:.1f}ms "
                    f"exceeds {self.latency_critical_ms}ms"
                )
            elif latency_ms > self.latency_warning_ms:
                logger.warning(
                    f"WARNING: Orchestration latency {latency_ms:.1f}ms "
                    f"exceeds target {self.latency_warning_ms}ms"
                )

    async def get_current_metrics(self, active_sessions: int) -> PerformanceSnapshot:
        """Capture current performance snapshot."""
        async with self._lock:
            memory_mb = self._process.memory_info().rss / 1024 / 1024
            cpu_percent = self._process.cpu_percent(interval=0.1)
            
            # Calculate percentiles
            sorted_latencies = sorted(self._latencies) if self._latencies else [0.0]
            avg_latency = sum(sorted_latencies) / len(sorted_latencies)
            
            p95_idx = int(len(sorted_latencies) * 0.95)
            p99_idx = int(len(sorted_latencies) * 0.99)
            
            p95 = sorted_latencies[p95_idx] if p95_idx < len(sorted_latencies) else 0.0
            p99 = sorted_latencies[p99_idx] if p99_idx < len(sorted_latencies) else 0.0
            
            snapshot = PerformanceSnapshot(
                timestamp=time.time(),
                active_sessions=active_sessions,
                memory_mb=round(memory_mb, 1),
                cpu_percent=round(cpu_percent, 1),
                avg_orchestration_latency_ms=round(avg_latency, 2),
                p95_orchestration_latency_ms=round(p95, 2),
                p99_orchestration_latency_ms=round(p99, 2),
            )
            
            self._snapshots.append(snapshot)
            
            # Check memory alerts
            if memory_mb > self.memory_critical_mb:
                logger.error(
                    f"CRITICAL: Memory usage {memory_mb:.1f}MB "
                    f"exceeds {self.memory_critical_mb}MB"
                )
            elif memory_mb > self.memory_warning_mb:
                logger.warning(
                    f"WARNING: Memory usage {memory_mb:.1f}MB "
                    f"exceeds {self.memory_warning_mb}MB"
                )
            
            return snapshot

    async def get_performance_report(self) -> dict:
        """Generate detailed performance report."""
        async with self._lock:
            if not self._snapshots:
                return {"status": "no_data"}
            
            latest = self._snapshots[-1]
            
            # Calculate trends
            if len(self._snapshots) >= 2:
                first = self._snapshots[0]
                memory_trend = latest.memory_mb - first.memory_mb
                latency_trend = (
                    latest.avg_orchestration_latency_ms 
                    - first.avg_orchestration_latency_ms
                )
            else:
                memory_trend = 0.0
                latency_trend = 0.0
            
            # Health status
            health = "healthy"
            if (
                latest.avg_orchestration_latency_ms > self.latency_critical_ms
                or latest.memory_mb > self.memory_critical_mb
            ):
                health = "critical"
            elif (
                latest.avg_orchestration_latency_ms > self.latency_warning_ms
                or latest.memory_mb > self.memory_warning_mb
            ):
                health = "warning"
            
            return {
                "health": health,
                "current": {
                    "active_sessions": latest.active_sessions,
                    "memory_mb": latest.memory_mb,
                    "cpu_percent": latest.cpu_percent,
                    "avg_latency_ms": latest.avg_orchestration_latency_ms,
                    "p95_latency_ms": latest.p95_orchestration_latency_ms,
                    "p99_latency_ms": latest.p99_orchestration_latency_ms,
                },
                "trends": {
                    "memory_delta_mb": round(memory_trend, 1),
                    "latency_delta_ms": round(latency_trend, 2),
                },
                "thresholds": {
                    "target_latency_ms": 20.0,
                    "warning_latency_ms": self.latency_warning_ms,
                    "critical_latency_ms": self.latency_critical_ms,
                    "warning_memory_mb": self.memory_warning_mb,
                    "critical_memory_mb": self.memory_critical_mb,
                },
                "samples": len(self._latencies),
            }

    async def reset(self) -> None:
        """Clear all collected metrics."""
        async with self._lock:
            self._latencies.clear()
            self._snapshots.clear()


# Global monitor singleton
_performance_monitor: Optional[PerformanceMonitor] = None


def get_performance_monitor() -> PerformanceMonitor:
    """Return the global performance monitor."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor
