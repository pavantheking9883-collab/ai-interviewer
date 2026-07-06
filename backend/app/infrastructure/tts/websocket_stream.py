"""
WebSocket Stream Integration - Component 11

Integrates with Phase 7 Audio Transport for streaming audio.
Sends binary audio data over WebSocket connections.

Features:
  - Binary audio streaming
  - Stream IDs
  - Chunk sequence numbers
  - Timestamps
  - End-of-stream messages
  - Interruption handling
  - Resume support
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import AsyncGenerator, Optional

from .audio_streamer import AudioStreamer
from .models import AudioChunk

logger = logging.getLogger(__name__)


class WebSocketAudioStream:
    """
    WebSocket audio streaming for Phase 7 integration.
    
    Sends audio chunks over WebSocket with metadata.
    """

    def __init__(self, websocket, stream_id: str):
        """
        Initialize WebSocket audio stream.
        
        Args:
            websocket: WebSocket connection (from Phase 7)
            stream_id: Unique stream identifier
        """
        self.websocket = websocket
        self.stream_id = stream_id
        self._active = True
        self._lock = asyncio.Lock()

    async def stream_audio(
        self,
        audio_streamer: AudioStreamer,
    ) -> None:
        """
        Stream audio chunks over WebSocket.
        
        Args:
            audio_streamer: AudioStreamer providing chunks
        """
        try:
            # Send start message
            await self._send_control_message("stream_start", {
                "stream_id": self.stream_id,
                "format": "mp3",
            })

            # Stream audio chunks
            async for chunk in audio_streamer.stream_from_generator(
                self._generate_chunks(audio_streamer)
            ):
                if not self._active:
                    logger.info(f"Stream {self.stream_id} interrupted")
                    break

                await self._send_audio_chunk(chunk)

                if chunk.is_final:
                    break

            # Send end message
            await self._send_control_message("stream_end", {
                "stream_id": self.stream_id,
            })

            logger.info(f"WebSocket stream {self.stream_id} completed")

        except Exception as e:
            logger.error(f"WebSocket streaming error: {e}")
            await self._send_control_message("stream_error", {
                "stream_id": self.stream_id,
                "error": str(e),
            })
            raise

    async def _generate_chunks(
        self,
        audio_streamer: AudioStreamer,
    ) -> AsyncGenerator[AudioChunk, None]:
        """Generate audio chunks from streamer."""
        # This would typically come from the actual audio generation
        # For now, it's a placeholder that yields from the streamer
        yield AudioChunk(sequence=0, data=b"", size_bytes=0, is_final=True)

    async def _send_audio_chunk(self, chunk: AudioChunk) -> None:
        """
        Send audio chunk over WebSocket.
        
        Args:
            chunk: AudioChunk to send
        """
        try:
            # Send chunk metadata (JSON)
            metadata = {
                "type": "audio_chunk",
                "stream_id": self.stream_id,
                "sequence": chunk.sequence,
                "size": chunk.size_bytes,
                "is_final": chunk.is_final,
                "timestamp": chunk.timestamp.isoformat(),
            }
            
            await self.websocket.send(json.dumps(metadata))
            
            # Send audio data (binary) if not empty
            if chunk.size_bytes > 0:
                await self.websocket.send(chunk.data)

        except Exception as e:
            logger.error(f"Failed to send audio chunk: {e}")
            raise

    async def _send_control_message(
        self,
        message_type: str,
        payload: dict,
    ) -> None:
        """
        Send control message over WebSocket.
        
        Args:
            message_type: Type of control message
            payload: Message payload
        """
        try:
            message = {
                "type": message_type,
                **payload,
            }
            await self.websocket.send(json.dumps(message))

        except Exception as e:
            logger.error(f"Failed to send control message: {e}")

    async def interrupt(self) -> None:
        """Interrupt active stream."""
        async with self._lock:
            self._active = False
            logger.info(f"Stream {self.stream_id} interrupted")

    async def resume(self) -> None:
        """Resume interrupted stream."""
        async with self._lock:
            self._active = True
            logger.info(f"Stream {self.stream_id} resumed")

    def is_active(self) -> bool:
        """Check if stream is active."""
        return self._active


class WebSocketStreamManager:
    """
    Manages WebSocket audio streams for Phase 7 integration.
    
    Handles multiple concurrent streams over different WebSocket connections.
    """

    def __init__(self):
        self._streams: dict[str, WebSocketAudioStream] = {}
        self._lock = asyncio.Lock()

    async def create_stream(
        self,
        websocket,
        stream_id: str,
    ) -> WebSocketAudioStream:
        """
        Create new WebSocket audio stream.
        
        Args:
            websocket: WebSocket connection
            stream_id: Unique stream identifier
        
        Returns:
            WebSocketAudioStream
        """
        async with self._lock:
            if stream_id in self._streams:
                logger.warning(f"Stream {stream_id} already exists, replacing")

            stream = WebSocketAudioStream(websocket, stream_id)
            self._streams[stream_id] = stream
            logger.info(f"Created WebSocket stream: {stream_id}")
            return stream

    async def get_stream(self, stream_id: str) -> Optional[WebSocketAudioStream]:
        """Get existing stream by ID."""
        async with self._lock:
            return self._streams.get(stream_id)

    async def remove_stream(self, stream_id: str) -> None:
        """Remove completed stream."""
        async with self._lock:
            if stream_id in self._streams:
                del self._streams[stream_id]
                logger.info(f"Removed WebSocket stream: {stream_id}")

    async def interrupt_stream(self, stream_id: str) -> bool:
        """
        Interrupt active stream.
        
        Returns:
            True if stream was interrupted
        """
        stream = await self.get_stream(stream_id)
        if stream:
            await stream.interrupt()
            return True
        return False

    async def get_active_streams(self) -> list[str]:
        """Get list of active stream IDs."""
        async with self._lock:
            return [
                stream_id
                for stream_id, stream in self._streams.items()
                if stream.is_active()
            ]

    def get_stream_count(self) -> int:
        """Get total number of streams."""
        return len(self._streams)


# Global WebSocket stream manager singleton
_ws_stream_manager: Optional[WebSocketStreamManager] = None


def get_ws_stream_manager() -> WebSocketStreamManager:
    """Get global WebSocket stream manager singleton."""
    global _ws_stream_manager
    if _ws_stream_manager is None:
        _ws_stream_manager = WebSocketStreamManager()
    return _ws_stream_manager


def reset_ws_stream_manager() -> None:
    """Reset WebSocket stream manager (useful for testing)."""
    global _ws_stream_manager
    _ws_stream_manager = None
