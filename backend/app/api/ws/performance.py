"""
Performance optimization for WebSocket infrastructure.

Targets:
- 10,000 idle WebSocket connections
- Heartbeat every 30 seconds
- Reconnect within 10 seconds
- Low memory footprint
- Non-blocking async
"""

import asyncio
import time
from collections import deque
from typing import Optional

import structlog

logger = structlog.get_logger(__name__)


class PerformanceMonitor:
    """Monitor WebSocket performance metrics."""

    def __init__(self, window_size: int = 60):
        """
        Initialize performance monitor.

        Args:
            window_size: Time window in seconds for metrics
        """
        self.window_size = window_size
        self.message_times = deque()  # (timestamp, duration_ms)
        self.connection_times = deque()  # (timestamp, duration_ms)
        self.errors = deque()  # (timestamp, error_code)

    def record_message(self, duration_ms: float) -> None:
        """Record message processing duration."""
        now = time.time()
        self.message_times.append((now, duration_ms))
        self._cleanup_old_entries(self.message_times)

    def record_connection(self, duration_ms: float) -> None:
        """Record connection establishment duration."""
        now = time.time()
        self.connection_times.append((now, duration_ms))
        self._cleanup_old_entries(self.connection_times)

    def record_error(self, error_code: str) -> None:
        """Record error."""
        now = time.time()
        self.errors.append((now, error_code))
        self._cleanup_old_entries(self.errors)

    def _cleanup_old_entries(self, deque_obj: deque) -> None:
        """Remove entries older than window."""
        cutoff = time.time() - self.window_size
        while deque_obj and deque_obj[0][0] < cutoff:
            deque_obj.popleft()

    def get_stats(self) -> dict:
        """Get performance statistics."""
        msg_durations = [d for _, d in self.message_times]
        conn_durations = [d for _, d in self.connection_times]

        return {
            "messages": {
                "count": len(msg_durations),
                "avg_ms": sum(msg_durations) / len(msg_durations) if msg_durations else 0,
                "max_ms": max(msg_durations) if msg_durations else 0,
                "min_ms": min(msg_durations) if msg_durations else 0,
            },
            "connections": {
                "count": len(conn_durations),
                "avg_ms": sum(conn_durations) / len(conn_durations) if conn_durations else 0,
                "max_ms": max(conn_durations) if conn_durations else 0,
                "min_ms": min(conn_durations) if conn_durations else 0,
            },
            "errors": {
                "count": len(self.errors),
                "by_code": self._count_errors_by_code(),
            },
        }

    def _count_errors_by_code(self) -> dict[str, int]:
        """Count errors by code."""
        counts = {}
        for _, code in self.errors:
            counts[code] = counts.get(code, 0) + 1
        return counts


class MessageBuffer:
    """
    Efficient message buffering for batch operations.

    Reduces memory fragmentation and improves throughput.
    """

    def __init__(self, max_size: int = 1000, flush_interval_ms: int = 100):
        """
        Initialize message buffer.

        Args:
            max_size: Maximum messages before auto-flush
            flush_interval_ms: Auto-flush interval in milliseconds
        """
        self.max_size = max_size
        self.flush_interval_ms = flush_interval_ms
        self.buffer: deque = deque()
        self.last_flush = time.time()

    def add(self, message: dict) -> None:
        """Add message to buffer."""
        self.buffer.append(message)

    def should_flush(self) -> bool:
        """Check if buffer should be flushed."""
        if len(self.buffer) >= self.max_size:
            return True

        elapsed_ms = (time.time() - self.last_flush) * 1000
        return elapsed_ms >= self.flush_interval_ms

    def flush(self) -> list[dict]:
        """Get buffered messages and clear buffer."""
        messages = list(self.buffer)
        self.buffer.clear()
        self.last_flush = time.time()
        return messages

    def get_size(self) -> int:
        """Get current buffer size."""
        return len(self.buffer)


class ConnectionPool:
    """
    Optimized connection pool for managing idle connections.

    Features:
    - Efficient connection reuse
    - Memory pooling
    - Connection recycling
    """

    def __init__(self, max_pool_size: int = 10000):
        """Initialize connection pool."""
        self.max_pool_size = max_pool_size
        self.active_connections = {}
        self.idle_connections: deque = deque()

    def acquire(self, connection_id: str, conn_info) -> None:
        """Add connection to pool."""
        if len(self.active_connections) < self.max_pool_size:
            self.active_connections[connection_id] = conn_info
        else:
            logger.warning(
                "Connection pool exhausted",
                max_size=self.max_pool_size,
                current_size=len(self.active_connections),
            )

    def release(self, connection_id: str) -> None:
        """Release connection from pool."""
        conn_info = self.active_connections.pop(connection_id, None)
        if conn_info:
            self.idle_connections.append(conn_info)

    def get_utilization(self) -> float:
        """Get pool utilization percentage."""
        if self.max_pool_size == 0:
            return 0.0
        return (len(self.active_connections) / self.max_pool_size) * 100

    def get_stats(self) -> dict:
        """Get pool statistics."""
        return {
            "active": len(self.active_connections),
            "idle": len(self.idle_connections),
            "max": self.max_pool_size,
            "utilization_percent": self.get_utilization(),
        }


# Performance Optimization Constants

# Target: 10,000 idle WebSocket connections
TARGET_IDLE_CONNECTIONS = 10000

# Heartbeat interval (seconds)
HEARTBEAT_INTERVAL = 30

# Reconnect timeout (seconds)
RECONNECT_TIMEOUT = 10

# Connection timeout (seconds)
CONNECTION_TIMEOUT = 60

# Message processing timeout (milliseconds)
MESSAGE_PROCESSING_TIMEOUT_MS = 5000

# Performance budgets (milliseconds)
PERF_BUDGET_MESSAGE_MS = 50  # < 50ms to handle message
PERF_BUDGET_CONNECTION_MS = 100  # < 100ms to establish connection
PERF_BUDGET_HEARTBEAT_MS = 10  # < 10ms to send heartbeat

# Message buffer settings
MESSAGE_BUFFER_MAX_SIZE = 1000
MESSAGE_BUFFER_FLUSH_INTERVAL_MS = 100

# Memory optimization: connection pool
CONNECTION_POOL_MAX_SIZE = 15000  # Support spikes up to 15k

# Async task limits
MAX_CONCURRENT_MESSAGE_HANDLERS = 100
MAX_CONCURRENT_CONNECTION_HANDLERS = 50


class PerformanceOptimizer:
    """Coordinates all performance optimizations."""

    def __init__(self):
        """Initialize performance optimizer."""
        self.monitor = PerformanceMonitor()
        self.connection_pool = ConnectionPool(CONNECTION_POOL_MAX_SIZE)
        self.message_buffers: dict[str, MessageBuffer] = {}

    def get_message_buffer(self, session_id: str) -> MessageBuffer:
        """Get or create message buffer for session."""
        if session_id not in self.message_buffers:
            self.message_buffers[session_id] = MessageBuffer(
                max_size=MESSAGE_BUFFER_MAX_SIZE,
                flush_interval_ms=MESSAGE_BUFFER_FLUSH_INTERVAL_MS,
            )
        return self.message_buffers[session_id]

    def get_stats(self) -> dict:
        """Get all performance stats."""
        return {
            "monitor": self.monitor.get_stats(),
            "connection_pool": self.connection_pool.get_stats(),
            "message_buffers": len(self.message_buffers),
            "targets": {
                "idle_connections": TARGET_IDLE_CONNECTIONS,
                "heartbeat_interval_s": HEARTBEAT_INTERVAL,
                "reconnect_timeout_s": RECONNECT_TIMEOUT,
                "perf_budget_message_ms": PERF_BUDGET_MESSAGE_MS,
                "perf_budget_connection_ms": PERF_BUDGET_CONNECTION_MS,
            },
        }
