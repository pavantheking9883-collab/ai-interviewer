"""
Audio Session - Part 4

Tracks metadata and statistics for an active audio stream.
Collects real-time metrics for monitoring and diagnostics.
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
import asyncio

from .protocol import AudioCodec


@dataclass
class LatencyStats:
    """Latency statistics for audio stream."""

    min_ms: float = float("inf")
    max_ms: float = 0.0
    avg_ms: float = 0.0
    p50_ms: float = 0.0  # Median
    p95_ms: float = 0.0  # 95th percentile
    p99_ms: float = 0.0  # 99th percentile

    _samples: list[float] = field(default_factory=list)

    def add_sample(self, latency_ms: float) -> None:
        """Add latency sample."""
        self._samples.append(latency_ms)
        self.min_ms = min(self.min_ms, latency_ms)
        self.max_ms = max(self.max_ms, latency_ms)

        # Recalculate percentiles
        if len(self._samples) > 0:
            sorted_samples = sorted(self._samples)
            n = len(sorted_samples)
            self.avg_ms = sum(sorted_samples) / n
            self.p50_ms = sorted_samples[n // 2]
            self.p95_ms = sorted_samples[int(n * 0.95)]
            self.p99_ms = sorted_samples[int(n * 0.99)]


@dataclass
class PacketLossStats:
    """Packet loss tracking."""

    total_expected: int = 0
    total_received: int = 0
    total_dropped: int = 0
    total_duplicates: int = 0
    total_out_of_order: int = 0

    @property
    def loss_rate(self) -> float:
        """Calculate packet loss rate (0.0 to 1.0)."""
        if self.total_expected == 0:
            return 0.0
        return self.total_dropped / self.total_expected

    @property
    def duplicate_rate(self) -> float:
        """Calculate duplicate rate."""
        if self.total_received == 0:
            return 0.0
        return self.total_duplicates / self.total_received


@dataclass
class JitterStats:
    """Jitter (delay variation) statistics."""

    min_ms: float = 0.0
    max_ms: float = 0.0
    avg_ms: float = 0.0

    _inter_arrival_times: list[float] = field(default_factory=list)

    def add_inter_arrival_time(self, time_ms: float) -> None:
        """Add inter-arrival time sample."""
        self._inter_arrival_times.append(time_ms)

        if len(self._inter_arrival_times) >= 2:
            # Jitter is variation in inter-arrival times
            times = self._inter_arrival_times[-2:]
            jitter = abs(times[1] - times[0])

            self.min_ms = min(self.min_ms, jitter) if self.min_ms > 0 else jitter
            self.max_ms = max(self.max_ms, jitter)

            if len(self._inter_arrival_times) > 1:
                self.avg_ms = (
                    sum(
                        abs(self._inter_arrival_times[i + 1] - self._inter_arrival_times[i])
                        for i in range(len(self._inter_arrival_times) - 1)
                    )
                    / (len(self._inter_arrival_times) - 1)
                )


class AudioSession:
    """
    Manages a single audio stream session.
    Tracks all metadata and collects metrics.
    """

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        user_id: str,
        codec: AudioCodec,
        sample_rate: int,
        bit_depth: int,
        channels: int,
    ):
        """Initialize audio session."""
        self.stream_id = stream_id
        self.session_id = session_id
        self.user_id = user_id
        self.codec = codec
        self.sample_rate = sample_rate
        self.bit_depth = bit_depth
        self.channels = channels

        # Timing
        self.created_at = datetime.now()
        self.started_at: Optional[datetime] = None
        self.ended_at: Optional[datetime] = None

        # Statistics
        self.bytes_received = 0
        self.packets_received = 0
        self.frames_received = 0
        self.chunks_processed = 0

        self.latency_stats = LatencyStats()
        self.packet_loss_stats = PacketLossStats()
        self.jitter_stats = JitterStats()

        # Real-time metrics
        self.last_packet_timestamp: Optional[float] = None
        self._chunk_sizes: list[int] = []
        self._inter_arrival_times: list[float] = []

        # Locks for thread-safety
        self._lock = asyncio.Lock()

        # Session state
        self._is_active = False

    async def start(self) -> None:
        """Mark session as started."""
        async with self._lock:
            self.started_at = datetime.now()
            self._is_active = True

    async def end(self) -> None:
        """Mark session as ended."""
        async with self._lock:
            self.ended_at = datetime.now()
            self._is_active = False

    async def record_chunk(
        self,
        chunk_size: int,
        sequence_number: int,
        timestamp_ms: float,
    ) -> None:
        """Record incoming audio chunk."""
        async with self._lock:
            self.bytes_received += chunk_size
            self.frames_received += 1
            self._chunk_sizes.append(chunk_size)

            # Track inter-arrival time
            if self.last_packet_timestamp is not None:
                inter_arrival = timestamp_ms - self.last_packet_timestamp
                self._inter_arrival_times.append(inter_arrival)
                self.jitter_stats.add_inter_arrival_time(inter_arrival)

            self.last_packet_timestamp = timestamp_ms

    async def record_latency(self, latency_ms: float) -> None:
        """Record frame processing latency."""
        async with self._lock:
            self.latency_stats.add_sample(latency_ms)

    async def record_packet_loss(self, expected: int, received: int) -> None:
        """Record packet loss statistics."""
        async with self._lock:
            self.packet_loss_stats.total_expected += expected
            self.packet_loss_stats.total_received += received
            self.packet_loss_stats.total_dropped += max(0, expected - received)

    async def record_duplicate(self) -> None:
        """Record duplicate packet."""
        async with self._lock:
            self.packet_loss_stats.total_duplicates += 1

    async def record_out_of_order(self) -> None:
        """Record out-of-order packet."""
        async with self._lock:
            self.packet_loss_stats.total_out_of_order += 1

    async def get_duration_ms(self) -> float:
        """Get session duration in milliseconds."""
        async with self._lock:
            if self.started_at is None:
                return 0.0

            end_time = self.ended_at or datetime.now()
            duration = (end_time - self.started_at).total_seconds()
            return duration * 1000

    async def get_average_chunk_size(self) -> float:
        """Get average chunk size in bytes."""
        async with self._lock:
            if not self._chunk_sizes:
                return 0.0
            return sum(self._chunk_sizes) / len(self._chunk_sizes)

    async def get_throughput_kbps(self) -> float:
        """Get average throughput in kilobits per second."""
        async with self._lock:
            duration_ms = await self.get_duration_ms()
            if duration_ms == 0:
                return 0.0

            duration_sec = duration_ms / 1000
            bits = self.bytes_received * 8
            kbps = bits / duration_sec / 1000
            return kbps

    async def get_summary(self) -> dict:
        """Get session summary statistics."""
        async with self._lock:
            duration_ms = await self.get_duration_ms()
            avg_chunk = await self.get_average_chunk_size()
            throughput = await self.get_throughput_kbps()

            return {
                "stream_id": self.stream_id,
                "session_id": self.session_id,
                "user_id": self.user_id,
                "codec": self.codec.name,
                "sample_rate": self.sample_rate,
                "bit_depth": self.bit_depth,
                "channels": self.channels,
                "duration_ms": duration_ms,
                "bytes_received": self.bytes_received,
                "frames_received": self.frames_received,
                "average_chunk_size": avg_chunk,
                "throughput_kbps": throughput,
                "latency": {
                    "min_ms": self.latency_stats.min_ms,
                    "max_ms": self.latency_stats.max_ms,
                    "avg_ms": self.latency_stats.avg_ms,
                    "p95_ms": self.latency_stats.p95_ms,
                    "p99_ms": self.latency_stats.p99_ms,
                },
                "packet_loss": {
                    "total_expected": self.packet_loss_stats.total_expected,
                    "total_received": self.packet_loss_stats.total_received,
                    "total_dropped": self.packet_loss_stats.total_dropped,
                    "loss_rate": self.packet_loss_stats.loss_rate,
                    "duplicate_rate": self.packet_loss_stats.duplicate_rate,
                },
                "jitter": {
                    "min_ms": self.jitter_stats.min_ms,
                    "max_ms": self.jitter_stats.max_ms,
                    "avg_ms": self.jitter_stats.avg_ms,
                },
            }
