"""
Audio Stream Controller - Part 3

Manages audio stream lifecycle with state machine.

States: IDLE → STARTING → STREAMING → PAUSED → STOPPING → STOPPED
                    ↓                    ↓
                  ERROR (from any state)

Operations: start, pause, resume, stop, cancel, error
"""

import asyncio
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class StreamState(Enum):
    """Audio stream lifecycle states."""

    IDLE = "IDLE"  # Initial state, no activity
    STARTING = "STARTING"  # Stream initialization in progress
    STREAMING = "STREAMING"  # Active audio streaming
    PAUSED = "PAUSED"  # Stream paused, can resume
    STOPPING = "STOPPING"  # Stream shutdown in progress
    STOPPED = "STOPPED"  # Stream fully stopped
    ERROR = "ERROR"  # Error state, requires recovery


class StreamEvent(Enum):
    """Stream state transition events."""

    START = "start"
    PAUSE = "pause"
    RESUME = "resume"
    STOP = "stop"
    CANCEL = "cancel"
    ERROR = "error"


@dataclass
class StreamStateTransition:
    """Record of a state transition."""

    from_state: StreamState
    to_state: StreamState
    event: StreamEvent
    timestamp: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None


class AudioStreamController:
    """
    Manages audio stream lifecycle with proper state transitions.
    Thread-safe using asyncio locks.
    """

    # Valid state transitions
    VALID_TRANSITIONS = {
        StreamState.IDLE: {StreamEvent.START},
        StreamState.STARTING: {
            StreamEvent.PAUSE,
            StreamEvent.STOP,
            StreamEvent.ERROR,
            StreamState.STREAMING,
        },
        StreamState.STREAMING: {StreamEvent.PAUSE, StreamEvent.STOP, StreamEvent.ERROR},
        StreamState.PAUSED: {StreamEvent.RESUME, StreamEvent.STOP, StreamEvent.ERROR},
        StreamState.STOPPING: {StreamEvent.ERROR},
        StreamState.STOPPED: {StreamEvent.START},
        StreamState.ERROR: {StreamEvent.START},
    }

    def __init__(self, stream_id: str):
        """Initialize stream controller."""
        self.stream_id = stream_id
        self._state = StreamState.IDLE
        self._lock = asyncio.Lock()

        # Transitions history (last 100)
        self._transitions: list[StreamStateTransition] = []
        self._max_history = 100

        # State change callbacks
        self._state_changed_handlers: list[
            Callable[[StreamState, StreamState], None]
        ] = []

        # Error state details
        self._error_reason: Optional[str] = None

    async def get_state(self) -> StreamState:
        """Get current stream state."""
        async with self._lock:
            return self._state

    async def start(self) -> bool:
        """Transition to STARTING state."""
        async with self._lock:
            return await self._transition(StreamEvent.START, StreamState.STARTING)

    async def streaming(self) -> bool:
        """Transition to STREAMING state (from STARTING)."""
        async with self._lock:
            if self._state != StreamState.STARTING:
                logger.warning(
                    f"Cannot transition to STREAMING from {self._state.value}"
                )
                return False
            return await self._transition_to(StreamState.STREAMING)

    async def pause(self) -> bool:
        """Transition to PAUSED state."""
        async with self._lock:
            return await self._transition(StreamEvent.PAUSE, StreamState.PAUSED)

    async def resume(self) -> bool:
        """Transition back to STREAMING from PAUSED."""
        async with self._lock:
            if self._state != StreamState.PAUSED:
                logger.warning(f"Cannot resume from state {self._state.value}")
                return False
            return await self._transition_to(StreamState.STREAMING)

    async def stop(self) -> bool:
        """Transition to STOPPING then STOPPED."""
        async with self._lock:
            if not await self._transition(StreamEvent.STOP, StreamState.STOPPING):
                return False
            # Immediate transition to STOPPED
            return await self._transition_to(StreamState.STOPPED)

    async def cancel(self) -> bool:
        """Cancel stream (force to STOPPED)."""
        async with self._lock:
            if not await self._transition(StreamEvent.CANCEL, StreamState.STOPPING):
                return False
            return await self._transition_to(StreamState.STOPPED)

    async def error(self, reason: str) -> bool:
        """Transition to ERROR state."""
        async with self._lock:
            self._error_reason = reason
            return await self._transition(
                StreamEvent.ERROR, StreamState.ERROR, error_reason=reason
            )

    async def reset(self) -> bool:
        """Reset to IDLE state (for reuse)."""
        async with self._lock:
            old_state = self._state
            self._state = StreamState.IDLE
            self._error_reason = None

            # Record transition
            transition = StreamStateTransition(
                from_state=old_state,
                to_state=StreamState.IDLE,
                event=StreamEvent.START,
            )
            self._transitions.append(transition)
            if len(self._transitions) > self._max_history:
                self._transitions.pop(0)

            # Notify callbacks
            await self._notify_state_changed(old_state, StreamState.IDLE)
            return True

    async def _transition(
        self,
        event: StreamEvent,
        target_state: StreamState,
        error_reason: Optional[str] = None,
    ) -> bool:
        """
        Attempt state transition with validation.

        Args:
            event: Transition event
            target_state: Desired target state
            error_reason: Optional error description

        Returns:
            True if transition successful
        """
        # Validate transition is allowed
        valid_targets = self.VALID_TRANSITIONS.get(self._state, set())
        if target_state not in valid_targets and event not in valid_targets:
            logger.warning(
                f"Invalid transition: {self._state.value} --[{event.value}]--> {target_state.value}"
            )
            return False

        old_state = self._state
        self._state = target_state

        # Record transition
        transition = StreamStateTransition(
            from_state=old_state,
            to_state=target_state,
            event=event,
            error=error_reason,
        )
        self._transitions.append(transition)
        if len(self._transitions) > self._max_history:
            self._transitions.pop(0)

        logger.info(
            f"Stream {self.stream_id}: {old_state.value} --[{event.value}]--> {target_state.value}"
        )

        # Notify callbacks
        await self._notify_state_changed(old_state, target_state)
        return True

    async def _transition_to(self, target_state: StreamState) -> bool:
        """Direct transition to state (internal)."""
        old_state = self._state
        self._state = target_state

        transition = StreamStateTransition(
            from_state=old_state,
            to_state=target_state,
            event=StreamEvent.START,  # Placeholder
        )
        self._transitions.append(transition)
        if len(self._transitions) > self._max_history:
            self._transitions.pop(0)

        await self._notify_state_changed(old_state, target_state)
        return True

    def subscribe_state_changed(
        self, handler: Callable[[StreamState, StreamState], None]
    ) -> None:
        """Subscribe to state change events."""
        self._state_changed_handlers.append(handler)

    async def _notify_state_changed(
        self, old_state: StreamState, new_state: StreamState
    ) -> None:
        """Notify all subscribers of state change."""
        for handler in self._state_changed_handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(old_state, new_state)
                else:
                    handler(old_state, new_state)
            except Exception as e:
                logger.error(f"Error in state change handler: {e}")

    def get_history(self, limit: int = 10) -> list[StreamStateTransition]:
        """Get recent state transitions."""
        return self._transitions[-limit:]

    def get_error_reason(self) -> Optional[str]:
        """Get current error reason."""
        return self._error_reason

    def is_active(self) -> bool:
        """Check if stream is in active state."""
        return self._state in [StreamState.STARTING, StreamState.STREAMING]

    def is_paused(self) -> bool:
        """Check if stream is paused."""
        return self._state == StreamState.PAUSED

    def is_stopped(self) -> bool:
        """Check if stream is stopped."""
        return self._state == StreamState.STOPPED

    def is_error(self) -> bool:
        """Check if stream is in error state."""
        return self._state == StreamState.ERROR

    async def wait_until_state(
        self, target_state: StreamState, timeout_sec: float = 30.0
    ) -> bool:
        """
        Wait for stream to reach a specific state.

        Args:
            target_state: State to wait for
            timeout_sec: Maximum wait time

        Returns:
            True if state reached, False if timeout
        """

        async def check_state():
            while await self.get_state() != target_state:
                await asyncio.sleep(0.01)

        try:
            await asyncio.wait_for(check_state(), timeout=timeout_sec)
            return True
        except asyncio.TimeoutError:
            return False
