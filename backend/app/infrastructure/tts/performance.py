"""
TTS Performance Monitor - Component 9

Monitors TTS performance and health in real-time.
Tracks against targets and raises alerts.

Targets:
  - First audio <500ms
  - Chunk latency <50ms
  - Support 100+ concurrent interviews
  - Memory usage monitoring
  - Queue size tracking
"""

from __future__ import annotations

import asyncio
import logging
import psutil
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Optional

from .config import TTSConfig, get_tts_config
from .models import TTSHealth

logger = logging.getLogger(__name__)


@dataclass
class PerformanceSnapshot:
    """Point-in-time performance snapshot."""

    timestamp: float
    active_syntheses: int
    avg_first_audio_ms: float
    avg_chunk_latency_ms: float
    memory_mb: float
    cpu_percent: float
    queue_size: int
    success_rate: float
    cache_hit_rate: float


class TTSPerformanceMonitor:
    """
    Monitors TTS performance against targets.
    
    Tracks latency, resource usage, and raises alerts
    when thresholds are exceeded.
    """

    def __init__(self, config: Optional[TTSConfig] = None):
        self.config = config or get_tts_config()
        self._process = psutil.Process()
        
        # Performance targets
        self.first_audio_target_ms = self.config.FIRST_AUDIO_TARGET_MS
        self.chunk_latency_target_ms = self.config.CHUNK_LATENCY_TARGET_MS
        
        # Alert thresholds
        self.first_audio_warning_ms = self.first_audio_target_ms
        self.first_audio_critical_ms = self.first_audio_target_ms * 2
        self.chunk_warning_ms = self.chunk_latency_target_ms
        self.chunk_critical_ms = self.chunk_latency_target_ms * 2
        self.memory_warning_mb = 500.0
        self.memory_critical_mb = 1000.0
        
        # Rolling windows
        self._first_audio_latencies: Deque[float] = deque(maxlen=100)
        self._chunk_latencies: Deque[float] = deque(maxlen=1000)
        
        # Snapshots
        self._snapshots: Deque[PerformanceSnapshot] = deque(maxlen=100)
        
        # State
        self._active_syntheses = 0
        self._queue_size = 0
        
        # Thread safety
        self._lock = asyncio.Lock()

    async def record_first_audio_latency(self, latency_ms: float) -> None:
        """
        Record first audio latency.
        
        Args:
            latency_ms: Latency in milliseconds
        """
        async with self._lock:
            self._first_audio_latencies.append(latency_ms)
            
            # Check thresholds
            if latency_ms > self.first_audio_critical_ms:
                logger.error(
                    f"CRITICAL: First audio latency {latency_ms:.1f}ms "
                    f"exceeds critical threshold {self.first_audio_critical_ms}ms"
                )
            elif latency_ms > self.first_audio_warning_ms:
                logger.warning(
                    f"WARNING: First audio latency {latency_ms:.1f}ms "
                    f"exceeds target {self.first_audio_warning_ms}ms"
                )

    async def record_chunk_latency(self, latency_ms: float) -> None:
        """
        Record chunk streaming latency.
        
        Args:
            latency_ms: Latency in milliseconds
        """
        async with self._lock:
            self._chunk_latencies.append(latency_ms)
            
            # Check thresholds
            if latency_ms > self.chunk_critical_ms:
                logger.error(
                    f"CRITICAL: Chunk latency {latency_ms:.1f}ms "
                    f"exceeds critical threshold {self.chunk_critical_ms}ms"
                )
            elif latency_ms > self.chunk_warning_ms:
                logger.warning(
                    f"WARNING: Chunk latency {latency_ms:.1f}ms "
                    f"exceeds target {self.chunk_warning_ms}ms"
                )

    async def update_active_syntheses(self, count: int) -> None:
        """Update count of active syntheses."""
        async with self._lock:
            self._active_syntheses = count

    async def update_queue_size(self, size: int) -> None:
        """Update queue size."""
        async with self._lock:
            self._queue_size = size

    async def take_snapshot(
        self,
        success_rate: float = 0.0,
        cache_hit_rate: float = 0.0,
    ) -> PerformanceSnapshot:
        """
        Capture current performance snapshot.
        
        Args:
            success_rate: Current success rate
            cache_hit_rate: Current cache hit rate
        
        Returns:
            PerformanceSnapshot
        """
        async with self._lock:
            # Calculate metrics
            avg_first_audio = (
                sum(self._first_audio_latencies) / len(self._first_audio_latencies)
                if self._first_audio_latencies else 0.0
            )
            
            avg_chunk = (
                sum(self._chunk_latencies) / len(self._chunk_latencies)
                if self._chunk_latencies else 0.0
            )
            
            # Get resource usage
            memory_mb = self._process.memory_info().rss / 1024 / 1024
            cpu_percent = self._process.cpu_percent(interval=0.1)
            
            # Create snapshot
            snapshot = PerformanceSnapshot(
                timestamp=time.time(),
                active_syntheses=self._active_syntheses,
                avg_first_audio_ms=round(avg_first_audio, 2),
                avg_chunk_latency_ms=round(avg_chunk, 2),
                memory_mb=round(memory_mb, 1),
                cpu_percent=round(cpu_percent, 1),
                queue_size=self._queue_size,
                success_rate=round(success_rate, 1),
                cache_hit_rate=round(cache_hit_rate, 1),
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

    async def get_current_performance(self) -> dict:
        """
        Get current performance metrics.
        
        Returns:
            Dictionary with current performance
        """
        snapshot = await self.take_snapshot()
        
        return {
            "timestamp": snapshot.timestamp,
            "active_syntheses": snapshot.active_syntheses,
            "latency": {
                "first_audio_ms": snapshot.avg_first_audio_ms,
                "chunk_ms": snapshot.avg_chunk_latency_ms,
                "first_audio_target_ms": self.first_audio_target_ms,
                "chunk_target_ms": self.chunk_latency_target_ms,
            },
            "resources": {
                "memory_mb": snapshot.memory_mb,
                "cpu_percent": snapshot.cpu_percent,
                "queue_size": snapshot.queue_size,
            },
            "rates": {
                "success_rate": snapshot.success_rate,
                "cache_hit_rate": snapshot.cache_hit_rate,
            },
        }

    async def get_health_status(self) -> TTSHealth:
        """
        Get health status.
        
        Returns:
            TTSHealth object
        """
        snapshot = await self.take_snapshot()
        
        # Determine overall health status
        issues = []
        status = "healthy"
        
        # Check latencies
        if snapshot.avg_first_audio_ms > self.first_audio_critical_ms:
            status = "unhealthy"
            issues.append(f"First audio latency critical: {snapshot.avg_first_audio_ms}ms")
        elif snapshot.avg_first_audio_ms > self.first_audio_warning_ms:
            if status == "healthy":
                status = "degraded"
            issues.append(f"First audio latency high: {snapshot.avg_first_audio_ms}ms")
        
        if snapshot.avg_chunk_latency_ms > self.chunk_critical_ms:
            status = "unhealthy"
            issues.append(f"Chunk latency critical: {snapshot.avg_chunk_latency_ms}ms")
        elif snapshot.avg_chunk_latency_ms > self.chunk_warning_ms:
            if status == "healthy":
                status = "degraded"
            issues.append(f"Chunk latency high: {snapshot.avg_chunk_latency_ms}ms")
        
        # Check memory
        if snapshot.memory_mb > self.memory_critical_mb:
            status = "unhealthy"
            issues.append(f"Memory usage critical: {snapshot.memory_mb}MB")
        elif snapshot.memory_mb > self.memory_warning_mb:
            if status == "healthy":
                status = "degraded"
            issues.append(f"Memory usage high: {snapshot.memory_mb}MB")
        
        # Check error rate
        error_rate = 100 - snapshot.success_rate
        if error_rate > 10:
            status = "unhealthy"
            issues.append(f"Error rate high: {error_rate:.1f}%")
        elif error_rate > 5:
            if status == "healthy":
                status = "degraded"
            issues.append(f"Error rate elevated: {error_rate:.1f}%")
        
        return TTSHealth(
            status=status,
            provider_available=True,
            cache_operational=True,
            avg_latency_ms=snapshot.avg_first_audio_ms,
            active_syntheses=snapshot.active_syntheses,
            queue_size=snapshot.queue_size,
            error_rate=error_rate,
            issues=issues,
        )

    async def get_performance_report(self) -> dict:
        """
        Generate comprehensive performance report.
        
        Returns:
            Dictionary with performance report
        """
        health = await self.get_health_status()
        current = await self.get_current_performance()
        
        # Calculate trends
        async with self._lock:
            if len(self._snapshots) >= 2:
                first = self._snapshots[0]
                latest = self._snapshots[-1]
                
                memory_trend = latest.memory_mb - first.memory_mb
                latency_trend = latest.avg_first_audio_ms - first.avg_first_audio_ms
            else:
                memory_trend = 0.0
                latency_trend = 0.0
        
        return {
            "health": health.to_dict(),
            "current": current,
            "trends": {
                "memory_delta_mb": round(memory_trend, 1),
                "latency_delta_ms": round(latency_trend, 2),
            },
            "thresholds": {
                "first_audio_target_ms": self.first_audio_target_ms,
                "first_audio_warning_ms": self.first_audio_warning_ms,
                "first_audio_critical_ms": self.first_audio_critical_ms,
                "chunk_target_ms": self.chunk_latency_target_ms,
                "chunk_warning_ms": self.chunk_warning_ms,
                "chunk_critical_ms": self.chunk_critical_ms,
                "memory_warning_mb": self.memory_warning_mb,
                "memory_critical_mb": self.memory_critical_mb,
            },
        }

    async def reset(self) -> None:
        """Reset performance monitor."""
        async with self._lock:
            self._first_audio_latencies.clear()
            self._chunk_latencies.clear()
            self._snapshots.clear()
            self._active_syntheses = 0
            self._queue_size = 0


# Global performance monitor singleton
_performance_monitor: Optional[TTSPerformanceMonitor] = None


def get_performance_monitor() -> TTSPerformanceMonitor:
    """Get global performance monitor singleton."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = TTSPerformanceMonitor()
    return _performance_monitor


def reset_performance_monitor() -> None:
    """Reset performance monitor (useful for testing)."""
    global _performance_monitor
    _performance_monitor = None
