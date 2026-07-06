"""
Performance Optimization - Part 10

Optimizes for:
- <20ms frame processing latency
- 100+ concurrent streams
- Zero blocking operations
- Memory reuse and minimal allocations
"""

import asyncio
import time
import logging
from typing import Dict, Optional, Callable
from dataclasses import dataclass, field
from collections import deque, defaultdict

logger = logging.getLogger(__name__)


@dataclass
class FrameProcessingMetrics:
    """Metrics for frame processing performance."""

    # Latency tracking
    frame_latencies_ms: deque = field(default_factory=lambda: deque(maxlen=1000))
    min_latency_ms: float = float("inf")
    max_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0

    # Throughput
    total_frames: int = 0
    total_bytes: int = 0
    start_time: Optional[float] = None

    # Memory
    peak_memory_usage: int = 0
    total_allocations: int = 0
    zero_copy_operations: int = 0

    def add_latency_sample(self, latency_ms: float) -> None:
        """Record a latency sample."""
        self.frame_latencies_ms.append(latency_ms)
        self.total_frames += 1

        self.min_latency_ms = min(self.min_latency_ms, latency_ms)
        self.max_latency_ms = max(self.max_latency_ms, latency_ms)

        # Recalculate percentiles
        if len(self.frame_latencies_ms) > 0:
            sorted_latencies = sorted(self.frame_latencies_ms)
            n = len(sorted_latencies)
            self.p50_latency_ms = sorted_latencies[n // 2]
            self.p95_latency_ms = sorted_latencies[int(n * 0.95)]
            self.p99_latency_ms = sorted_latencies[int(n * 0.99)]

    def get_throughput_mbps(self) -> float:
        """Get current throughput in Mbps."""
        if self.start_time is None or self.total_bytes == 0:
            return 0.0

        elapsed_sec = time.time() - self.start_time
        if elapsed_sec == 0:
            return 0.0

        megabits = (self.total_bytes * 8) / (1024 * 1024)
        return megabits / elapsed_sec

    def get_average_latency_ms(self) -> float:
        """Get average latency."""
        if len(self.frame_latencies_ms) == 0:
            return 0.0
        return sum(self.frame_latencies_ms) / len(self.frame_latencies_ms)


class StreamPool:
    """
    Memory pool for reusing stream objects.
    Reduces allocation overhead for high concurrency.
    """

    def __init__(self, initial_size: int = 10):
        """Initialize stream pool."""
        self._pool: deque = deque(maxlen=initial_size)
        self._available_count = 0
        self._total_created = 0

    async def acquire(self) -> Dict:
        """Get or create a stream object."""
        if len(self._pool) > 0:
            return self._pool.popleft()

        self._total_created += 1
        return {
            "buffers": [],
            "state": None,
            "stats": FrameProcessingMetrics(),
        }

    async def release(self, stream_obj: Dict) -> None:
        """Return stream object to pool."""
        # Clear references
        stream_obj["buffers"].clear()
        stream_obj["state"] = None

        if len(self._pool) < self._pool.maxlen:
            self._pool.append(stream_obj)


class ProcessingPipeline:
    """
    Efficient frame processing with batching and pipelining.
    Processes frames with minimal context switching.
    """

    def __init__(self, batch_size: int = 32, max_concurrent_streams: int = 100):
        """Initialize processing pipeline."""
        self.batch_size = batch_size
        self.max_concurrent_streams = max_concurrent_streams

        # Stream management
        self._active_streams: Dict[str, Dict] = {}
        self._stream_pool = StreamPool(initial_size=max_concurrent_streams)

        # Processing queue
        self._process_queue: asyncio.Queue = asyncio.Queue(maxsize=1000)

        # Metrics
        self.metrics_by_stream: Dict[str, FrameProcessingMetrics] = {}
        self.total_processed_frames = 0
        self.total_dropped_frames = 0

        # Locks
        self._stream_lock = asyncio.Lock()

    async def register_stream(self, stream_id: str) -> bool:
        """Register a new audio stream."""
        if len(self._active_streams) >= self.max_concurrent_streams:
            logger.warning(
                f"Cannot register stream {stream_id}: "
                f"max concurrent streams ({self.max_concurrent_streams}) reached"
            )
            return False

        async with self._stream_lock:
            if stream_id in self._active_streams:
                return False

            stream_obj = await self._stream_pool.acquire()
            self._active_streams[stream_id] = stream_obj
            self.metrics_by_stream[stream_id] = FrameProcessingMetrics()
            self.metrics_by_stream[stream_id].start_time = time.time()

            logger.info(
                f"Stream {stream_id} registered "
                f"(active: {len(self._active_streams)}/{self.max_concurrent_streams})"
            )
            return True

    async def unregister_stream(self, stream_id: str) -> None:
        """Unregister a stream."""
        async with self._stream_lock:
            if stream_id in self._active_streams:
                stream_obj = self._active_streams.pop(stream_id)
                await self._stream_pool.release(stream_obj)
                logger.info(
                    f"Stream {stream_id} unregistered "
                    f"(active: {len(self._active_streams)})"
                )

    async def queue_frame(
        self,
        stream_id: str,
        frame_data: bytes,
        callback: Optional[Callable] = None,
    ) -> bool:
        """
        Queue a frame for processing.

        Returns:
            True if queued, False if queue full
        """
        if stream_id not in self._active_streams:
            logger.warning(f"Frame for unknown stream {stream_id}")
            return False

        frame_item = {
            "stream_id": stream_id,
            "data": frame_data,
            "callback": callback,
            "enqueue_time": time.time(),
        }

        try:
            self._process_queue.put_nowait(frame_item)
            return True
        except asyncio.QueueFull:
            self.total_dropped_frames += 1
            logger.warning(f"Frame dropped for {stream_id} (queue full)")
            return False

    async def process_batch(self) -> int:
        """
        Process a batch of frames with minimal latency.

        Returns:
            Number of frames processed
        """
        batch = []

        # Collect batch
        for _ in range(self.batch_size):
            try:
                frame_item = self._process_queue.get_nowait()
                batch.append(frame_item)
            except asyncio.QueueEmpty:
                break

        if not batch:
            return 0

        # Process batch
        for frame_item in batch:
            stream_id = frame_item["stream_id"]
            start_time = time.time()

            # Track latency
            queue_latency = (start_time - frame_item["enqueue_time"]) * 1000

            if stream_id in self.metrics_by_stream:
                metrics = self.metrics_by_stream[stream_id]
                metrics.total_bytes += len(frame_item["data"])

            # Execute callback if provided
            if frame_item["callback"]:
                try:
                    if asyncio.iscoroutinefunction(frame_item["callback"]):
                        await frame_item["callback"](frame_item["data"])
                    else:
                        frame_item["callback"](frame_item["data"])
                except Exception as e:
                    logger.error(f"Error processing frame for {stream_id}: {e}")

            # Track processing latency
            processing_time = (time.time() - start_time) * 1000

            if stream_id in self.metrics_by_stream:
                self.metrics_by_stream[stream_id].add_latency_sample(processing_time)

            self.total_processed_frames += 1

        return len(batch)

    async def get_performance_report(self) -> dict:
        """Get performance metrics across all streams."""
        async with self._stream_lock:
            stream_metrics = {}

            for stream_id, metrics in self.metrics_by_stream.items():
                stream_metrics[stream_id] = {
                    "frames_processed": metrics.total_frames,
                    "bytes_processed": metrics.total_bytes,
                    "throughput_mbps": metrics.get_throughput_mbps(),
                    "latency": {
                        "min_ms": metrics.min_latency_ms,
                        "max_ms": metrics.max_latency_ms,
                        "avg_ms": metrics.get_average_latency_ms(),
                        "p50_ms": metrics.p50_latency_ms,
                        "p95_ms": metrics.p95_latency_ms,
                        "p99_ms": metrics.p99_latency_ms,
                    },
                }

            return {
                "active_streams": len(self._active_streams),
                "max_concurrent_streams": self.max_concurrent_streams,
                "total_processed_frames": self.total_processed_frames,
                "total_dropped_frames": self.total_dropped_frames,
                "queue_size": self._process_queue.qsize(),
                "stream_metrics": stream_metrics,
            }

    def is_overloaded(self) -> bool:
        """Check if pipeline is overloaded."""
        queue_utilization = self._process_queue.qsize() / self._process_queue.maxsize
        stream_utilization = (
            len(self._active_streams) / self.max_concurrent_streams
        )

        return queue_utilization > 0.8 or stream_utilization > 0.9


@dataclass
class PerformanceBudget:
    """Performance budget constraints."""

    max_frame_latency_ms: float = 20.0  # <20ms frame processing
    max_concurrent_streams: int = 100  # Support 100 concurrent streams
    max_queue_depth: int = 1000  # Max frames in queue
    target_throughput_mbps: float = 10.0  # Min 10 Mbps per stream
    zero_blocking_timeout_sec: float = 0.1  # Max time for any blocking op


class PerformanceMonitor:
    """
    Monitors performance against budget.
    Alerts when targets are violated.
    """

    def __init__(self, budget: Optional[PerformanceBudget] = None):
        """Initialize performance monitor."""
        self.budget = budget or PerformanceBudget()
        self._violations: deque = deque(maxlen=100)

    async def check_frame_latency(
        self, stream_id: str, latency_ms: float
    ) -> Optional[str]:
        """Check if frame latency violates budget."""
        if latency_ms > self.budget.max_frame_latency_ms:
            violation = f"High latency on {stream_id}: {latency_ms:.2f}ms"
            self._violations.append(violation)
            return violation
        return None

    async def check_throughput(
        self, stream_id: str, throughput_mbps: float
    ) -> Optional[str]:
        """Check if throughput meets budget."""
        if throughput_mbps < self.budget.target_throughput_mbps:
            violation = (
                f"Low throughput on {stream_id}: {throughput_mbps:.2f} Mbps"
            )
            self._violations.append(violation)
            return violation
        return None

    def get_violations(self, limit: int = 10) -> list[str]:
        """Get recent performance violations."""
        return list(self._violations)[-limit:]
