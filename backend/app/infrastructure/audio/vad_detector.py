"""
Streaming Detection - Part 2

Detects speech states and transitions.
Provides high-level API for tracking speech start/stop events.

States:
  - SILENCE: No speech detected
  - SPEECH: Speech detected
  - UNCERTAIN: Ambiguous (transition zone)
"""

import asyncio
import logging
from enum import Enum
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Callable, List

from .vad import ActivityState, VADResult

logger = logging.getLogger(__name__)


class SpeechState(Enum):
    """High-level speech state."""

    INITIAL = "initial"  # No activity yet
    SILENCE = "silence"  # Confirmed silence
    SPEECH_STARTING = "speech_starting"  # Potential speech start
    SPEECH = "speech"  # Confirmed speech
    SPEECH_ENDING = "speech_ending"  # Potential speech end
    SPEECH_ENDED = "speech_ended"  # Confirmed speech end


@dataclass
class SpeechTransition:
    """Record of a speech state transition."""

    from_state: SpeechState
    to_state: SpeechState
    timestamp: datetime
    confidence: float
    reason: Optional[str] = None


class SpeechDetector:
    """
    Detects speech transitions and segments.
    Provides state machine for tracking speech activity.
    """

    def __init__(
        self,
        stream_id: str,
        speech_threshold: float = 0.5,
        silence_threshold: float = 0.3,
        uncertain_threshold: float = 0.4,
        min_speech_frames: int = 5,  # Minimum frames to confirm speech start
        min_silence_frames: int = 10,  # Minimum frames to confirm speech end
    ):
        """Initialize speech detector."""
        self.stream_id = stream_id
        self.speech_threshold = speech_threshold
        self.silence_threshold = silence_threshold
        self.uncertain_threshold = uncertain_threshold
        self.min_speech_frames = min_speech_frames
        self.min_silence_frames = min_silence_frames

        # State tracking
        self._current_state = SpeechState.INITIAL
        self._consecutive_speech_frames = 0
        self._consecutive_silence_frames = 0
        self._consecutive_uncertain_frames = 0

        # Transition history
        self._transitions: List[SpeechTransition] = []
        self._max_history = 100

        # Callbacks
        self._callbacks: dict = {}

        # Statistics
        self.total_frames = 0
        self.speech_start_count = 0
        self.speech_end_count = 0

        # Lock
        self._lock = asyncio.Lock()

        logger.info(f"SpeechDetector initialized for stream {stream_id}")

    async def process_vad_result(self, vad_result: VADResult) -> Optional[SpeechState]:
        """
        Process VAD result and update internal state.

        Returns:
            New state if transition occurred, None otherwise
        """
        async with self._lock:
            self.total_frames += 1
            old_state = self._current_state

            # Update frame counters
            if vad_result.state == ActivityState.SPEECH:
                self._consecutive_speech_frames += 1
                self._consecutive_silence_frames = 0
                self._consecutive_uncertain_frames = 0
            elif vad_result.state == ActivityState.SILENCE:
                self._consecutive_speech_frames = 0
                self._consecutive_silence_frames += 1
                self._consecutive_uncertain_frames = 0
            else:  # UNCERTAIN
                self._consecutive_speech_frames = 0
                self._consecutive_silence_frames = 0
                self._consecutive_uncertain_frames += 1

            # State machine transitions
            new_state = await self._update_state(vad_result.confidence)

            # Record transition if state changed
            if new_state != old_state:
                transition = SpeechTransition(
                    from_state=old_state,
                    to_state=new_state,
                    timestamp=datetime.now(),
                    confidence=vad_result.confidence,
                )
                self._transitions.append(transition)
                if len(self._transitions) > self._max_history:
                    self._transitions.pop(0)

                logger.info(
                    f"Stream {self.stream_id}: {old_state.value} → {new_state.value} "
                    f"(confidence: {vad_result.confidence:.3f})"
                )

                # Trigger callbacks
                await self._trigger_callbacks(old_state, new_state, vad_result.confidence)

                return new_state

            return None

    async def _update_state(self, confidence: float) -> SpeechState:
        """Update state based on confidence and frame counts."""

        # State machine
        if self._current_state == SpeechState.INITIAL:
            if confidence > self.speech_threshold:
                if self._consecutive_speech_frames >= self.min_speech_frames:
                    self._current_state = SpeechState.SPEECH
                    self.speech_start_count += 1
                else:
                    self._current_state = SpeechState.SPEECH_STARTING
            elif confidence < self.silence_threshold:
                self._current_state = SpeechState.SILENCE

        elif self._current_state == SpeechState.SILENCE:
            if confidence > self.speech_threshold:
                if self._consecutive_speech_frames >= self.min_speech_frames:
                    self._current_state = SpeechState.SPEECH
                    self.speech_start_count += 1
                else:
                    self._current_state = SpeechState.SPEECH_STARTING

        elif self._current_state == SpeechState.SPEECH_STARTING:
            if confidence > self.speech_threshold:
                if self._consecutive_speech_frames >= self.min_speech_frames:
                    self._current_state = SpeechState.SPEECH
                    self.speech_start_count += 1
            elif confidence < self.silence_threshold:
                self._current_state = SpeechState.SILENCE

        elif self._current_state == SpeechState.SPEECH:
            if confidence < self.silence_threshold:
                if self._consecutive_silence_frames >= self.min_silence_frames:
                    self._current_state = SpeechState.SPEECH_ENDED
                    self.speech_end_count += 1
                else:
                    self._current_state = SpeechState.SPEECH_ENDING

        elif self._current_state == SpeechState.SPEECH_ENDING:
            if confidence > self.speech_threshold:
                self._current_state = SpeechState.SPEECH
            elif confidence < self.silence_threshold:
                if self._consecutive_silence_frames >= self.min_silence_frames:
                    self._current_state = SpeechState.SPEECH_ENDED
                    self.speech_end_count += 1

        elif self._current_state == SpeechState.SPEECH_ENDED:
            # Stay in SPEECH_ENDED until explicitly reset or silence confirmed
            if self._consecutive_silence_frames > self.min_silence_frames * 2:
                self._current_state = SpeechState.SILENCE

        return self._current_state

    async def _trigger_callbacks(
        self, old_state: SpeechState, new_state: SpeechState, confidence: float
    ) -> None:
        """Trigger registered callbacks for state transition."""
        key = (old_state, new_state)

        if key in self._callbacks:
            handler = self._callbacks[key]
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(old_state, new_state, confidence)
                else:
                    handler(old_state, new_state, confidence)
            except Exception as e:
                logger.error(f"Error in transition callback: {e}")

    def subscribe_transition(
        self,
        from_state: SpeechState,
        to_state: SpeechState,
        handler: Callable,
    ) -> None:
        """Subscribe to a specific state transition."""
        key = (from_state, to_state)
        self._callbacks[key] = handler
        logger.debug(f"Subscribed to {from_state.value} → {to_state.value}")

    async def get_state(self) -> SpeechState:
        """Get current speech state."""
        async with self._lock:
            return self._current_state

    async def is_speech_active(self) -> bool:
        """Check if speech is currently being detected."""
        async with self._lock:
            return self._current_state in [
                SpeechState.SPEECH,
                SpeechState.SPEECH_ENDING,
                SpeechState.SPEECH_STARTING,
            ]

    async def reset(self) -> None:
        """Reset detector to initial state."""
        async with self._lock:
            self._current_state = SpeechState.INITIAL
            self._consecutive_speech_frames = 0
            self._consecutive_silence_frames = 0
            self._consecutive_uncertain_frames = 0
            logger.info(f"SpeechDetector reset for stream {self.stream_id}")

    def get_history(self, limit: int = 10) -> List[SpeechTransition]:
        """Get recent state transitions."""
        return self._transitions[-limit:]

    async def get_statistics(self) -> dict:
        """Get detector statistics."""
        async with self._lock:
            return {
                "stream_id": self.stream_id,
                "current_state": self._current_state.value,
                "total_frames": self.total_frames,
                "speech_start_count": self.speech_start_count,
                "speech_end_count": self.speech_end_count,
                "consecutive_speech_frames": self._consecutive_speech_frames,
                "consecutive_silence_frames": self._consecutive_silence_frames,
                "consecutive_uncertain_frames": self._consecutive_uncertain_frames,
            }
