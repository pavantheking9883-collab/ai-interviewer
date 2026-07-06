"""
Audio Buffers - Part 2

Async circular buffers for incoming and outgoing audio streams.
Designed for low-latency (<100ms), high-throughput operation.

Features:
  - Circular buffer design for efficient memory reuse
  - Async enqueue/dequeue with proper synchronization
  - Overflow protection with optional backpressure
  - Peek operations for non-destructive reads
  - Automatic memory reuse to minimize allocations
"""

import asyncio
from typing import Optional, List
from dataclasses import dataclass
from enum import Enum
import time


class BufferOverflowStrategy(Enum):
    """Strategy when buffer reaches capacity."""

    RAISE = "raise"  # Raise exception
    DROP_OLDEST = "drop_oldest"  # Remove oldest frame
    BACKPRESSURE = "backpressure"  # Wait for space


@dataclass
class BufferMetrics:
    """Metrics for buffer monitoring."""

    total_enqueued: int = 0
    total_dequeued: int = 0
    total_dropped: int = 0
    peak_utilization: float = 0.0
    current_utilization: float = 0.0
    average_latency_ms: float = 0.0
    overflow_count: int = 0


class AsyncCircularBuffer:
    """
    Async circular buffer for audio frames.
    
    Thread-safe, lock-free when possible, minimal allocations.
    Target latency: <100ms for enqueue/dequeue operations.
    """

    def __init__(
        self,
        max_frames: int = 512,
        frame_size: int = 4096,
        overflow_strategy: BufferOverflowStrategy = BufferOverflowStrategy.BACKPRESSURE,
    ):
        """
        Initialize circular buffer.

        Args:
            max_frames: Maximum number of frames to buffer
            frame_size: Maximum bytes per frame (preallocated)
            overflow_strategy: How to handle overflow conditions
        """
        self.max_frames = max_frames
        self.frame_size = frame_size
        self.overflow_strategy = overflow_strategy

        # Circular buffer storage (preallocated for performance)
        self._buffer: List[Optional[bytes]] = [None] * max_frames
        self._timestamps: List[float] = [0.0] * max_frames

        # Pointers for circular buffer
        self._head = 0  # Next write position
        self._tail = 0  # Next read position
        self._count = 0  # Current items in buffer

        # Synchronization primitives
        self._lock = asyncio.Lock()
        self._not_empty = asyncio.Condition(self._lock)
        self._not_full = asyncio.Condition(self._lock)

        # Metrics
        self.metrics = BufferMetrics()

        # Latency tracking
        self._enqueue_times: dict[int, float] = {}

    async def enqueue(self, data: bytes, timeout_ms: float = 5000) -> bool:
        """
        Add frame to buffer.

        Args:
            data: Audio frame data
            timeout_ms: Max wait time in milliseconds

        Returns:
            True if enqueued, False if dropped/timeout

        Raises:
            Exception: If overflow_strategy is RAISE and buffer full
        """
        if len(data) > self.frame_size:
            # Truncate oversized frames
            data = data[: self.frame_size]

        timeout_sec = timeout_ms / 1000.0

        async with self._not_full:
            # Wait if buffer full (with timeout for backpressure strategy)
            if self.overflow_strategy == BufferOverflowStrategy.BACKPRESSURE:
                try:
                    while self._count >= self.max_frames:
                        await asyncio.wait_for(
                            self._not_full.wait(), timeout=timeout_sec
                        )
                except asyncio.TimeoutError:
                    self.metrics.overflow_count += 1
                    return False

            elif self.overflow_strategy == BufferOverflowStrategy.DROP_OLDEST:
                if self._count >= self.max_frames:
                    # Drop oldest frame
                    await self._dequeue_internal()
                    self.metrics.total_dropped += 1

            elif self.overflow_strategy == BufferOverflowStrategy.RAISE:
                if self._count >= self.max_frames:
                    self.metrics.overflow_count += 1
                    raise OverflowError(
                        f"Buffer overflow: {self._count}/{self.max_frames} frames"
                    )

            # Add frame to buffer
            self._buffer[self._head] = data
            self._timestamps[self._head] = time.time()
            self._enqueue_times[self._head] = self._timestamps[self._head]

            self._head = (self._head + 1) % self.max_frames
            self._count += 1
            self.metrics.total_enqueued += 1

            # Update metrics
            utilization = self._count / self.max_frames
            self.metrics.current_utilization = utilization
            if utilization > self.metrics.peak_utilization:
                self.metrics.peak_utilization = utilization

            # Signal waiting dequeuers
            self._not_empty.notify()

        return True

    async def dequeue(self, timeout_ms: float = 5000) -> Optional[bytes]:
        """
        Remove and return oldest frame from buffer.

        Args:
            timeout_ms: Max wait time for data availability

        Returns:
            Frame data or None if timeout
        """
        timeout_sec = timeout_ms / 1000.0

        async with self._not_empty:
            # Wait for data available (with timeout)
            try:
                while self._count == 0:
                    await asyncio.wait_for(
                        self._not_empty.wait(), timeout=timeout_sec
                    )
            except asyncio.TimeoutError:
                return None

            data = await self._dequeue_internal()
            self._not_full.notify()

        return data

    async def _dequeue_internal(self) -> Optional[bytes]:
        """Internal dequeue without locking (must be called with lock held)."""
        if self._count == 0:
            return None

        data = self._buffer[self._tail]

        # Calculate latency for this frame
        enqueue_time = self._enqueue_times.get(self._tail, 0)
        if enqueue_time > 0:
            latency_ms = (time.time() - enqueue_time) * 1000
            # Simple exponential moving average
            alpha = 0.3
            self.metrics.average_latency_ms = (
                alpha * latency_ms
                + (1 - alpha) * self.metrics.average_latency_ms
            )
            del self._enqueue_times[self._tail]

        self._buffer[self._tail] = None
        self._tail = (self._tail + 1) % self.max_frames
        self._count -= 1
        self.metrics.total_dequeued += 1

        return data

    async def peek(self, offset: int = 0) -> Optional[bytes]:
        """
        View frame without removing it.

        Args:
            offset: Position relative to tail (0 = oldest)

        Returns:
            Frame data or None
        """
        if offset >= self._count or offset < 0:
            return None

        async with self._lock:
            idx = (self._tail + offset) % self.max_frames
            return self._buffer[idx]

    async def flush(self) -> int:
        """
        Remove all frames from buffer.

        Returns:
            Number of frames dropped
        """
        async with self._not_full:
            dropped = self._count
            self._buffer = [None] * self.max_frames
            self._head = 0
            self._tail = 0
            self._count = 0
            self._enqueue_times.clear()
            self._not_empty.notify_all()

        return dropped

    async def size(self) -> int:
        """Get current frame count."""
        async with self._lock:
            return self._count

    async def capacity(self) -> int:
        """Get available space in frames."""
        async with self._lock:
            return self.max_frames - self._count

    async def is_empty(self) -> bool:
        """Check if buffer is empty."""
        async with self._lock:
            return self._count == 0

    async def is_full(self) -> bool:
        """Check if buffer is full."""
        async with self._lock:
            return self._count >= self.max_frames

    def get_metrics(self) -> BufferMetrics:
        """Get current buffer metrics."""
        return self.metrics

    def reset_metrics(self) -> None:
        """Reset metrics counters."""
        self.metrics = BufferMetrics()


class AudioBufferPool:
    """
    Manages incoming and outgoing audio buffers for a stream.
    Coordinates flow control between producer and consumer.
    """

    def __init__(
        self,
        stream_id: str,
        max_frames: int = 512,
        frame_size: int = 4096,
    ):
        """Initialize buffer pool for a stream."""
        self.stream_id = stream_id

        # Separate buffers for input and output
        self.incoming = AsyncCircularBuffer(
            max_frames=max_frames,
            frame_size=frame_size,
            overflow_strategy=BufferOverflowStrategy.BACKPRESSURE,
        )

        self.outgoing = AsyncCircularBuffer(
            max_frames=max_frames,
            frame_size=frame_size,
            overflow_strategy=BufferOverflowStrategy.BACKPRESSURE,
        )

    async def get_status(self) -> dict:
        """Get buffer status for monitoring."""
        return {
            "stream_id": self.stream_id,
            "incoming": {
                "size": await self.incoming.size(),
                "capacity": await self.incoming.capacity(),
                "metrics": self.incoming.get_metrics(),
            },
            "outgoing": {
                "size": await self.outgoing.size(),
                "capacity": await self.outgoing.capacity(),
                "metrics": self.outgoing.get_metrics(),
            },
        }

    async def flush_all(self) -> int:
        """Flush both buffers."""
        dropped_in = await self.incoming.flush()
        dropped_out = await self.outgoing.flush()
        return dropped_in + dropped_out
