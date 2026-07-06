"""
Audio Streamer - Component 6

Handles streaming of generated audio to clients.
Provides chunking, buffering, flow control, and backpressure handling.

Features:
  - Chunk splitting
  - Async buffering with queue
  - Pause/resume support
  - Cancellation
  - Backpressure handling
  - Flow control
  - Chunk latency tracking
"""

from __future__ import annotations

import asyncio
import logging
import time
from enum import Enum
from typing import AsyncGenerator, Optional

from .config import TTSConfig, get_tts_config
from .exceptions import StreamingError
from .models import AudioChunk

logger = logging.getLogger(__name__)


class StreamState(str, Enum):
    """Audio stream state."""

    READY = "ready"
    STREAMING = "streaming"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class AudioStreamer:
    """
    Audio streaming manager.
    
    Handles chunking, buffering, and streaming of audio data.
    Supports pause/resume and cancellation.
    """

    def __init__(
        self,
        stream_id: str,
        config: Optional[TTSConfig] = None,
    ):
        self.stream_id = stream_id
        self.config = config or get_tts_config()
        
        # State
        self.state = StreamState.READY
        self._paused = False
        self._cancelled = False
        
        # Buffering
        self._buffer: asyncio.Queue[Optional[AudioChunk]] = asyncio.Queue(maxsize=100)
        self._buffer_size_bytes = 0
        
        # Statistics
        self._chunks_sent = 0
        self._bytes_sent = 0
        self._start_time: Optional[float] = None
        self._chunk_latencies: list[float] = []
        
        # Flow control
        self._lock = asyncio.Lock()

    async def stream(
        self,
        audio_data: bytes,
        chunk_size: Optional[int] = None,
    ) -> AsyncGenerator[AudioChunk, None]:
        """
        Stream complete audio data as chunks.
        
        Args:
            audio_data: Complete audio bytes
            chunk_size: Size of each chunk (defaults to config)
        
        Yields:
            AudioChunk objects
        """
        if self.state != StreamState.READY:
            raise StreamingError(f"Cannot stream in state: {self.state}")

        self.state = StreamState.STREAMING
        self._start_time = time.time()
        
        chunk_size = chunk_size or self.config.STREAM_CHUNK_SIZE
        sequence = 0

        try:
            # Split audio into chunks
            for i in range(0, len(audio_data), chunk_size):
                # Check cancellation
                if self._cancelled:
                    logger.info(f"Stream {self.stream_id} cancelled")
                    self.state = StreamState.CANCELLED
                    return

                # Handle pause
                while self._paused:
                    await asyncio.sleep(0.1)

                # Extract chunk
                chunk_data = audio_data[i:i + chunk_size]
                is_final = (i + chunk_size) >= len(audio_data)

                # Create chunk
                chunk_start = time.time()
                chunk = AudioChunk(
                    sequence=sequence,
                    data=chunk_data,
                    size_bytes=len(chunk_data),
                    is_final=is_final,
                )

                # Track latency
                chunk_latency = (time.time() - chunk_start) * 1000
                self._chunk_latencies.append(chunk_latency)

                # Send chunk
                yield chunk

                # Update statistics
                self._chunks_sent += 1
                self._bytes_sent += len(chunk_data)
                sequence += 1

                # Small delay to prevent overwhelming client
                await asyncio.sleep(0.001)

            self.state = StreamState.COMPLETED
            logger.info(
                f"Stream {self.stream_id} completed: {self._chunks_sent} chunks, "
                f"{self._bytes_sent} bytes in {time.time() - self._start_time:.2f}s"
            )

        except Exception as e:
            self.state = StreamState.FAILED
            logger.error(f"Stream {self.stream_id} failed: {e}")
            raise StreamingError(f"Streaming failed: {e}")

    async def stream_from_generator(
        self,
        audio_generator: AsyncGenerator[AudioChunk, None],
    ) -> AsyncGenerator[AudioChunk, None]:
        """
        Stream audio chunks from an async generator.
        
        Args:
            audio_generator: Async generator yielding AudioChunk
        
        Yields:
            AudioChunk objects
        """
        if self.state != StreamState.READY:
            raise StreamingError(f"Cannot stream in state: {self.state}")

        self.state = StreamState.STREAMING
        self._start_time = time.time()

        try:
            async for chunk in audio_generator:
                # Check cancellation
                if self._cancelled:
                    logger.info(f"Stream {self.stream_id} cancelled")
                    self.state = StreamState.CANCELLED
                    return

                # Handle pause
                while self._paused:
                    await asyncio.sleep(0.1)

                # Track latency
                chunk_start = time.time()
                yield chunk
                chunk_latency = (time.time() - chunk_start) * 1000
                self._chunk_latencies.append(chunk_latency)

                # Update statistics
                self._chunks_sent += 1
                self._bytes_sent += chunk.size_bytes

                # Check if final
                if chunk.is_final:
                    break

            self.state = StreamState.COMPLETED
            logger.info(
                f"Stream {self.stream_id} completed: {self._chunks_sent} chunks, "
                f"{self._bytes_sent} bytes in {time.time() - self._start_time:.2f}s"
            )

        except Exception as e:
            self.state = StreamState.FAILED
            logger.error(f"Stream {self.stream_id} failed: {e}")
            raise StreamingError(f"Streaming failed: {e}")

    async def buffer_chunks(
        self,
        audio_generator: AsyncGenerator[AudioChunk, None],
    ) -> None:
        """
        Buffer chunks from generator into queue.
        
        Args:
            audio_generator: Async generator yielding AudioChunk
        """
        try:
            async for chunk in audio_generator:
                if self._cancelled:
                    break

                await self._buffer.put(chunk)
                self._buffer_size_bytes += chunk.size_bytes

                if chunk.is_final:
                    break

            # Signal end of stream
            await self._buffer.put(None)

        except Exception as e:
            logger.error(f"Buffering error: {e}")
            await self._buffer.put(None)  # Signal error

    async def read_buffered(self) -> AsyncGenerator[AudioChunk, None]:
        """
        Read chunks from buffer.
        
        Yields:
            AudioChunk objects from buffer
        """
        while True:
            chunk = await self._buffer.get()
            
            if chunk is None:
                # End of stream
                break
            
            yield chunk
            
            if chunk.is_final:
                break

    async def pause(self) -> None:
        """Pause streaming."""
        async with self._lock:
            if self.state == StreamState.STREAMING:
                self._paused = True
                self.state = StreamState.PAUSED
                logger.info(f"Stream {self.stream_id} paused")

    async def resume(self) -> None:
        """Resume streaming."""
        async with self._lock:
            if self.state == StreamState.PAUSED:
                self._paused = False
                self.state = StreamState.STREAMING
                logger.info(f"Stream {self.stream_id} resumed")

    async def cancel(self) -> None:
        """Cancel streaming."""
        async with self._lock:
            self._cancelled = True
            self.state = StreamState.CANCELLED
            logger.info(f"Stream {self.stream_id} cancelled")

    def get_stats(self) -> dict:
        """
        Get streaming statistics.
        
        Returns:
            Dictionary with streaming stats
        """
        duration = 0.0
        if self._start_time:
            duration = time.time() - self._start_time

        avg_chunk_latency = 0.0
        if self._chunk_latencies:
            avg_chunk_latency = sum(self._chunk_latencies) / len(self._chunk_latencies)

        throughput_kbps = 0.0
        if duration > 0:
            throughput_kbps = (self._bytes_sent * 8) / duration / 1000

        return {
            "stream_id": self.stream_id,
            "state": self.state.value,
            "chunks_sent": self._chunks_sent,
            "bytes_sent": self._bytes_sent,
            "duration_seconds": round(duration, 2),
            "avg_chunk_latency_ms": round(avg_chunk_latency, 2),
            "throughput_kbps": round(throughput_kbps, 2),
            "buffer_size_bytes": self._buffer_size_bytes,
            "buffer_items": self._buffer.qsize(),
        }


class StreamManager:
    """
    Manages multiple audio streams.
    
    Tracks active streams and provides stream lifecycle management.
    """

    def __init__(self):
        self._streams: dict[str, AudioStreamer] = {}
        self._lock = asyncio.Lock()

    async def create_stream(
        self,
        stream_id: str,
        config: Optional[TTSConfig] = None,
    ) -> AudioStreamer:
        """
        Create new audio stream.
        
        Args:
            stream_id: Unique stream identifier
            config: TTS configuration
        
        Returns:
            AudioStreamer instance
        """
        async with self._lock:
            if stream_id in self._streams:
                # Return existing stream
                return self._streams[stream_id]

            streamer = AudioStreamer(stream_id, config)
            self._streams[stream_id] = streamer
            logger.info(f"Created stream: {stream_id}")
            return streamer

    async def get_stream(self, stream_id: str) -> Optional[AudioStreamer]:
        """Get existing stream by ID."""
        async with self._lock:
            return self._streams.get(stream_id)

    async def remove_stream(self, stream_id: str) -> None:
        """Remove completed stream."""
        async with self._lock:
            if stream_id in self._streams:
                del self._streams[stream_id]
                logger.info(f"Removed stream: {stream_id}")

    async def get_active_streams(self) -> list[str]:
        """Get list of active stream IDs."""
        async with self._lock:
            return [
                stream_id
                for stream_id, streamer in self._streams.items()
                if streamer.state in [StreamState.STREAMING, StreamState.PAUSED]
            ]

    def get_stream_count(self) -> int:
        """Get total number of streams."""
        return len(self._streams)


# Global stream manager singleton
_stream_manager: Optional[StreamManager] = None


def get_stream_manager() -> StreamManager:
    """Get global stream manager singleton."""
    global _stream_manager
    if _stream_manager is None:
        _stream_manager = StreamManager()
    return _stream_manager
