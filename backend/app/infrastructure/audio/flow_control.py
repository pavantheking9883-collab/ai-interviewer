"""
Flow Control - Part 9

Implements packet ordering, backpressure, and reliability.
Features: sequence validation, duplicate detection, missing packet detection,
          reordering protection, buffer overflow detection, backpressure handling.
"""

import asyncio
import time
import logging
from typing import Optional, Set, Deque
from collections import deque
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SequenceWindow:
    """Sliding window for sequence number tracking."""

    base: int  # Oldest expected sequence
    max_size: int  # Window size
    received: Set[int]  # Received sequence numbers in window

    def __post_init__(self):
        self.received = set()

    def is_in_window(self, seq: int) -> bool:
        """Check if sequence is in expected window."""
        return self.base <= seq < self.base + self.max_size

    def is_duplicate(self, seq: int) -> bool:
        """Check if sequence was already received."""
        return seq in self.received

    def add(self, seq: int) -> bool:
        """Add sequence to window. Returns True if new."""
        if self.is_duplicate(seq):
            return False
        self.received.add(seq)
        return True

    def get_missing(self) -> list[int]:
        """Get missing sequence numbers in current window."""
        return [seq for seq in range(self.base, self.base + self.max_size) 
                if seq not in self.received]

    def advance(self, new_base: int) -> None:
        """Advance window base (acknowledge up to new_base)."""
        if new_base <= self.base:
            return
        # Remove acknowledged sequences
        for seq in list(self.received):
            if seq < new_base:
                self.received.discard(seq)
        self.base = new_base


class FlowController:
    """
    Manages flow control for a single audio stream.
    Detects packet loss, duplicates, reordering, and enforces backpressure.
    """

    def __init__(
        self,
        stream_id: str,
        window_size: int = 128,  # Sliding window for sequence tracking
        backpressure_threshold: float = 0.8,  # Buffer utilization trigger
    ):
        """Initialize flow controller."""
        self.stream_id = stream_id
        self.window_size = window_size
        self.backpressure_threshold = backpressure_threshold

        # Sequence tracking
        self.sequence_window = SequenceWindow(base=0, max_size=window_size)
        self._expected_next_seq = 0
        self._last_seq = -1

        # Out-of-order buffer (for reordering)
        self._reorder_buffer: Deque[tuple[int, bytes]] = deque(maxlen=window_size)

        # Statistics
        self.total_packets = 0
        self.total_duplicates = 0
        self.total_missing = 0
        self.total_out_of_order = 0
        self.reorder_buffer_peak = 0

        # Backpressure state
        self._backpressure_active = False
        self._backpressure_time: Optional[float] = None

        # Locks
        self._lock = asyncio.Lock()

    async def validate_sequence(self, seq: int) -> dict:
        """
        Validate incoming sequence number.

        Returns:
            {
                'valid': bool,
                'is_duplicate': bool,
                'is_out_of_order': bool,
                'missing_count': int,
                'reorder_buffer_size': int,
            }
        """
        async with self._lock:
            self.total_packets += 1

            # Check window bounds
            if not self.sequence_window.is_in_window(seq):
                if seq < self.sequence_window.base:
                    # Very old packet
                    return {
                        "valid": False,
                        "is_duplicate": True,
                        "is_out_of_order": True,
                        "missing_count": 0,
                        "reorder_buffer_size": len(self._reorder_buffer),
                    }

            # Check for duplicate
            if self.sequence_window.is_duplicate(seq):
                self.total_duplicates += 1
                return {
                    "valid": False,
                    "is_duplicate": True,
                    "is_out_of_order": False,
                    "missing_count": 0,
                    "reorder_buffer_size": len(self._reorder_buffer),
                }

            # Add to window
            self.sequence_window.add(seq)

            # Check for missing packets
            missing = self.sequence_window.get_missing()
            if len(missing) > 0:
                self.total_missing += len(missing)

            # Check for out-of-order
            is_out_of_order = seq < self._expected_next_seq
            if is_out_of_order:
                self.total_out_of_order += 1

            # Update expected
            if seq == self._expected_next_seq:
                self._expected_next_seq = seq + 1
                # Check if we can advance window after reorder buffer
                while len(self._reorder_buffer) > 0:
                    buffered_seq, _ = self._reorder_buffer[0]
                    if buffered_seq == self._expected_next_seq:
                        self._reorder_buffer.popleft()
                        self._expected_next_seq += 1
                    else:
                        break

            self._last_seq = seq

            result = {
                "valid": True,
                "is_duplicate": False,
                "is_out_of_order": is_out_of_order,
                "missing_count": len(missing),
                "reorder_buffer_size": len(self._reorder_buffer),
            }

            return result

    async def buffer_out_of_order(self, seq: int, data: bytes) -> bool:
        """
        Buffer an out-of-order packet for later processing.

        Returns:
            True if buffered, False if buffer full
        """
        async with self._lock:
            if len(self._reorder_buffer) >= self.window_size:
                return False

            self._reorder_buffer.append((seq, data))
            self.reorder_buffer_peak = max(
                self.reorder_buffer_peak, len(self._reorder_buffer)
            )
            return True

    async def get_buffered_packets(self) -> list[tuple[int, bytes]]:
        """Get reordered packets ready for processing."""
        async with self._lock:
            result = []
            while len(self._reorder_buffer) > 0:
                seq, data = self._reorder_buffer[0]
                if seq == self._expected_next_seq:
                    result.append((seq, data))
                    self._reorder_buffer.popleft()
                    self._expected_next_seq += 1
                else:
                    break
            return result

    async def check_backpressure(self, buffer_utilization: float) -> bool:
        """
        Check if backpressure should be applied.

        Args:
            buffer_utilization: Current buffer utilization (0.0 to 1.0)

        Returns:
            True if backpressure active
        """
        async with self._lock:
            is_critical = buffer_utilization >= self.backpressure_threshold

            if is_critical and not self._backpressure_active:
                self._backpressure_active = True
                self._backpressure_time = time.time()
                logger.warning(
                    f"Stream {self.stream_id}: Backpressure activated "
                    f"(utilization: {buffer_utilization:.1%})"
                )

            elif not is_critical and self._backpressure_active:
                duration_sec = time.time() - (self._backpressure_time or 0)
                self._backpressure_active = False
                logger.info(
                    f"Stream {self.stream_id}: Backpressure released "
                    f"(duration: {duration_sec:.2f}s)"
                )

            return self._backpressure_active

    async def get_statistics(self) -> dict:
        """Get flow control statistics."""
        async with self._lock:
            total_loss = self.total_missing + self.total_duplicates
            loss_rate = (
                (total_loss / self.total_packets) if self.total_packets > 0 else 0.0
            )

            return {
                "stream_id": self.stream_id,
                "total_packets": self.total_packets,
                "total_duplicates": self.total_duplicates,
                "total_missing": self.total_missing,
                "total_out_of_order": self.total_out_of_order,
                "packet_loss_rate": loss_rate,
                "reorder_buffer_peak": self.reorder_buffer_peak,
                "backpressure_active": self._backpressure_active,
                "sequence_window_base": self.sequence_window.base,
            }


class CongestionDetector:
    """
    Detects network congestion based on packet loss and latency.
    Recommends backpressure decisions.
    """

    def __init__(self, stream_id: str):
        """Initialize congestion detector."""
        self.stream_id = stream_id
        self._latency_samples: Deque[float] = deque(maxlen=100)
        self._loss_samples: Deque[float] = deque(maxlen=100)
        self._jitter_samples: Deque[float] = deque(maxlen=100)

    async def record_latency(self, latency_ms: float) -> None:
        """Record frame latency."""
        self._latency_samples.append(latency_ms)

    async def record_loss(self, loss_rate: float) -> None:
        """Record packet loss rate."""
        self._loss_samples.append(loss_rate)

    async def record_jitter(self, jitter_ms: float) -> None:
        """Record jitter."""
        self._jitter_samples.append(jitter_ms)

    async def is_congested(self) -> bool:
        """
        Detect if network is congested.

        Criteria:
        - High packet loss rate (>5%)
        - High latency variance (jitter >50ms)
        - Sustained high latency (>100ms)
        """
        if len(self._loss_samples) < 10:
            return False

        recent_loss = list(self._loss_samples)[-10:]
        avg_loss = sum(recent_loss) / len(recent_loss)

        if avg_loss > 0.05:  # >5% loss
            return True

        if len(self._jitter_samples) >= 10:
            recent_jitter = list(self._jitter_samples)[-10:]
            avg_jitter = sum(recent_jitter) / len(recent_jitter)
            if avg_jitter > 50.0:  # >50ms jitter
                return True

        if len(self._latency_samples) >= 10:
            recent_latency = list(self._latency_samples)[-10:]
            avg_latency = sum(recent_latency) / len(recent_latency)
            if avg_latency > 100.0:  # >100ms latency
                return True

        return False

    async def get_congestion_report(self) -> dict:
        """Get detailed congestion report."""
        if len(self._latency_samples) == 0:
            return {"congested": False, "metrics": {}}

        latencies = list(self._latency_samples)
        losses = list(self._loss_samples)
        jitters = list(self._jitter_samples)

        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        max_latency = max(latencies) if latencies else 0
        avg_loss = sum(losses) / len(losses) if losses else 0
        avg_jitter = sum(jitters) / len(jitters) if jitters else 0

        return {
            "congested": await self.is_congested(),
            "metrics": {
                "average_latency_ms": avg_latency,
                "max_latency_ms": max_latency,
                "average_loss_rate": avg_loss,
                "average_jitter_ms": avg_jitter,
                "samples_count": {
                    "latency": len(latencies),
                    "loss": len(losses),
                    "jitter": len(jitters),
                },
            },
        }
