"""
Monitoring - Part 11

Collects and aggregates audio transport metrics.
Metrics: latency, buffer utilization, packet loss, jitter, chunk size, stream duration, active count.
"""

import asyncio
import time
import logging
from typing import Dict, Optional
from dataclasses import dataclass, field
from collections import deque, defaultdict
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class MetricPoint:
    """Single metric measurement."""

    timestamp: datetime
    value: float
    stream_id: Optional[str] = None


@dataclass
class MetricSeries:
    """Time series of metric measurements."""

    name: str
    points: deque = field(default_factory=lambda: deque(maxlen=10000))
    min_value: float = float("inf")
    max_value: float = 0.0

    def add(self, value: float, stream_id: Optional[str] = None) -> None:
        """Add measurement."""
        point = MetricPoint(
            timestamp=datetime.now(),
            value=value,
            stream_id=stream_id,
        )
        self.points.append(point)
        self.min_value = min(self.min_value, value)
        self.max_value = max(self.max_value, value)

    def get_average(self, last_n: int = 100) -> float:
        """Get average of last N measurements."""
        if len(self.points) == 0:
            return 0.0
        recent = list(self.points)[-last_n:]
        return sum(p.value for p in recent) / len(recent)

    def get_recent(self, seconds: int = 60) -> list[MetricPoint]:
        """Get measurements from last N seconds."""
        cutoff = time.time() - seconds
        return [
            p
            for p in self.points
            if p.timestamp.timestamp() >= cutoff
        ]


class AudioMetricsCollector:
    """
    Collects audio transport metrics from all streams.
    Aggregates and provides insights for monitoring and debugging.
    """

    def __init__(self):
        """Initialize metrics collector."""
        self._metrics: Dict[str, MetricSeries] = defaultdict(
            lambda: MetricSeries(name="")
        )

        # Stream-specific metrics
        self._stream_metrics: Dict[str, Dict] = defaultdict(dict)

        # Global statistics
        self.total_streams_created = 0
        self.total_streams_destroyed = 0
        self.peak_concurrent_streams = 0
        self.current_active_streams = 0

        # Timing
        self.start_time = time.time()

        # Lock
        self._lock = asyncio.Lock()

    async def record_frame_latency(
        self, stream_id: str, latency_ms: float
    ) -> None:
        """Record frame processing latency."""
        async with self._lock:
            key = f"frame_latency_ms:{stream_id}"
            if key not in self._metrics:
                self._metrics[key] = MetricSeries(name=key)
            self._metrics[key].add(latency_ms, stream_id)

    async def record_buffer_utilization(
        self, stream_id: str, utilization: float
    ) -> None:
        """Record buffer utilization (0.0 to 1.0)."""
        async with self._lock:
            key = f"buffer_utilization:{stream_id}"
            if key not in self._metrics:
                self._metrics[key] = MetricSeries(name=key)
            self._metrics[key].add(utilization, stream_id)

    async def record_packet_loss(
        self, stream_id: str, loss_rate: float
    ) -> None:
        """Record packet loss rate."""
        async with self._lock:
            key = f"packet_loss_rate:{stream_id}"
            if key not in self._metrics:
                self._metrics[key] = MetricSeries(name=key)
            self._metrics[key].add(loss_rate, stream_id)

    async def record_jitter(self, stream_id: str, jitter_ms: float) -> None:
        """Record jitter."""
        async with self._lock:
            key = f"jitter_ms:{stream_id}"
            if key not in self._metrics:
                self._metrics[key] = MetricSeries(name=key)
            self._metrics[key].add(jitter_ms, stream_id)

    async def record_chunk_size(
        self, stream_id: str, size_bytes: int
    ) -> None:
        """Record audio chunk size."""
        async with self._lock:
            key = f"chunk_size_bytes:{stream_id}"
            if key not in self._metrics:
                self._metrics[key] = MetricSeries(name=key)
            self._metrics[key].add(float(size_bytes), stream_id)

    async def record_stream_duration(
        self, stream_id: str, duration_ms: float
    ) -> None:
        """Record stream duration."""
        async with self._lock:
            key = f"stream_duration_ms:{stream_id}"
            if key not in self._metrics:
                self._metrics[key] = MetricSeries(name=key)
            self._metrics[key].add(duration_ms, stream_id)

    async def record_stream_created(self) -> None:
        """Record stream creation."""
        async with self._lock:
            self.total_streams_created += 1
            self.current_active_streams += 1
            self.peak_concurrent_streams = max(
                self.peak_concurrent_streams, self.current_active_streams
            )

    async def record_stream_destroyed(self) -> None:
        """Record stream destruction."""
        async with self._lock:
            self.current_active_streams = max(0, self.current_active_streams - 1)

    async def record_stream_metric(
        self, stream_id: str, metric_name: str, value: float
    ) -> None:
        """Record custom stream metric."""
        async with self._lock:
            if stream_id not in self._stream_metrics:
                self._stream_metrics[stream_id] = {}
            self._stream_metrics[stream_id][metric_name] = value

    async def get_stream_metrics(self, stream_id: str) -> dict:
        """Get all metrics for a stream."""
        async with self._lock:
            result = {
                "stream_id": stream_id,
                "metrics": {},
            }

            # Find all metrics for this stream
            for key, series in self._metrics.items():
                if stream_id in key:
                    result["metrics"][key] = {
                        "current": series.points[-1].value
                        if series.points
                        else 0,
                        "average": series.get_average(100),
                        "min": series.min_value,
                        "max": series.max_value,
                    }

            # Add custom metrics
            if stream_id in self._stream_metrics:
                result["custom_metrics"] = self._stream_metrics[stream_id]

            return result

    async def get_global_metrics(self) -> dict:
        """Get global metrics across all streams."""
        async with self._lock:
            uptime_sec = time.time() - self.start_time

            # Aggregate metrics
            all_latencies = []
            all_losses = []
            all_jitters = []
            all_utilizations = []

            for key, series in self._metrics.items():
                if series.points:
                    if "latency" in key:
                        all_latencies.extend([p.value for p in series.points])
                    elif "loss" in key:
                        all_losses.extend([p.value for p in series.points])
                    elif "jitter" in key:
                        all_jitters.extend([p.value for p in series.points])
                    elif "utilization" in key:
                        all_utilizations.extend([p.value for p in series.points])

            return {
                "uptime_seconds": uptime_sec,
                "total_streams_created": self.total_streams_created,
                "total_streams_destroyed": self.total_streams_destroyed,
                "current_active_streams": self.current_active_streams,
                "peak_concurrent_streams": self.peak_concurrent_streams,
                "aggregated_metrics": {
                    "latency_ms": {
                        "avg": (
                            sum(all_latencies) / len(all_latencies)
                            if all_latencies
                            else 0
                        ),
                        "min": min(all_latencies) if all_latencies else 0,
                        "max": max(all_latencies) if all_latencies else 0,
                    },
                    "packet_loss_rate": {
                        "avg": (
                            sum(all_losses) / len(all_losses)
                            if all_losses
                            else 0
                        ),
                        "max": max(all_losses) if all_losses else 0,
                    },
                    "jitter_ms": {
                        "avg": (
                            sum(all_jitters) / len(all_jitters)
                            if all_jitters
                            else 0
                        ),
                        "max": max(all_jitters) if all_jitters else 0,
                    },
                    "buffer_utilization": {
                        "avg": (
                            sum(all_utilizations) / len(all_utilizations)
                            if all_utilizations
                            else 0
                        ),
                        "max": max(all_utilizations) if all_utilizations else 0,
                    },
                },
            }

    async def get_top_metrics(
        self, metric_name: str, limit: int = 10
    ) -> list[dict]:
        """Get top N streams by metric."""
        async with self._lock:
            matching = [
                (key, series)
                for key, series in self._metrics.items()
                if metric_name in key
            ]

            # Sort by latest value descending
            matching.sort(
                key=lambda x: (x[1].points[-1].value if x[1].points else 0),
                reverse=True,
            )

            result = []
            for key, series in matching[:limit]:
                if series.points:
                    result.append({
                        "metric": key,
                        "value": series.points[-1].value,
                        "stream_id": series.points[-1].stream_id,
                    })

            return result

    async def get_health_status(self) -> dict:
        """Get overall health status."""
        global_metrics = await self.get_global_metrics()

        # Determine health based on metrics
        latency = global_metrics["aggregated_metrics"]["latency_ms"]["avg"]
        loss_rate = global_metrics["aggregated_metrics"]["packet_loss_rate"]["avg"]
        utilization = global_metrics["aggregated_metrics"]["buffer_utilization"]["avg"]

        # Health thresholds
        if latency > 50 or loss_rate > 0.05 or utilization > 0.9:
            health = "DEGRADED"
        elif latency > 20 or loss_rate > 0.02 or utilization > 0.7:
            health = "WARNING"
        else:
            health = "HEALTHY"

        return {
            "health": health,
            "details": {
                "latency_ms": latency,
                "packet_loss_rate": loss_rate,
                "buffer_utilization": utilization,
            },
        }
