"""
Edge TTS Provider - Component 4

Production implementation using Microsoft Edge TTS.
Provides async speech synthesis with streaming support.

Features:
  - Async speech synthesis
  - Streaming generation
  - SSML support
  - Voice style control
  - Speaking rate/pitch/volume adjustment
  - Automatic retries
  - Timeout handling
  - Graceful reconnection
  - Error recovery
"""

from __future__ import annotations

import asyncio
import logging
from typing import AsyncGenerator, Optional

import edge_tts

from .config import TTSConfig, get_tts_config
from .exceptions import (
    ProviderConnectionError,
    SynthesisError,
    TimeoutError as TTSTimeoutError,
)
from .models import AudioChunk, AudioFormat, VoiceStyle

logger = logging.getLogger(__name__)


class EdgeTTSProvider:
    """
    Microsoft Edge TTS provider implementation.
    
    Provides production-ready speech synthesis using Edge TTS library.
    Handles streaming, retries, timeouts, and error recovery.
    """

    def __init__(self, config: Optional[TTSConfig] = None):
        self.config = config or get_tts_config()
        self._active_syntheses = 0
        self._lock = asyncio.Lock()

    async def synthesize(
        self,
        text: str,
        voice_name: str,
        rate: Optional[str] = None,
        pitch: Optional[str] = None,
        volume: Optional[str] = None,
        style: Optional[VoiceStyle] = None,
        use_ssml: bool = False,
    ) -> bytes:
        """
        Synthesize speech from text (non-streaming).
        
        Args:
            text: Text to synthesize
            voice_name: Voice identifier
            rate: Speaking rate override
            pitch: Pitch override
            volume: Volume override
            style: Voice style
            use_ssml: Use SSML formatting
        
        Returns:
            Complete audio data as bytes
        
        Raises:
            SynthesisError: If synthesis fails
            TTSTimeoutError: If operation times out
        """
        logger.info(f"Synthesizing text with voice {voice_name}: {text[:50]}...")

        # Build speech text
        speech_text = self._build_speech_text(
            text=text,
            rate=rate or self.config.SPEECH_RATE,
            pitch=pitch or self.config.SPEECH_PITCH,
            volume=volume or self.config.SPEECH_VOLUME,
            style=style,
            use_ssml=use_ssml,
        )

        # Perform synthesis with retries
        for attempt in range(self.config.RETRY_COUNT + 1):
            try:
                async with self._lock:
                    self._active_syntheses += 1

                try:
                    audio_data = await asyncio.wait_for(
                        self._do_synthesize(voice_name, speech_text),
                        timeout=self.config.CONNECTION_TIMEOUT,
                    )
                    
                    logger.info(f"Synthesis complete: {len(audio_data)} bytes")
                    return audio_data

                finally:
                    async with self._lock:
                        self._active_syntheses -= 1

            except asyncio.TimeoutError:
                if attempt == self.config.RETRY_COUNT:
                    raise TTSTimeoutError("synthesis", self.config.CONNECTION_TIMEOUT)
                logger.warning(f"Synthesis timeout, retrying ({attempt + 1}/{self.config.RETRY_COUNT})")
                await asyncio.sleep(1 * (attempt + 1))

            except Exception as e:
                if attempt == self.config.RETRY_COUNT:
                    raise SynthesisError(f"Synthesis failed: {e}", retryable=False)
                logger.warning(f"Synthesis error, retrying ({attempt + 1}/{self.config.RETRY_COUNT}): {e}")
                await asyncio.sleep(1 * (attempt + 1))

        raise SynthesisError("Synthesis failed after all retries", retryable=False)

    async def synthesize_stream(
        self,
        text: str,
        voice_name: str,
        rate: Optional[str] = None,
        pitch: Optional[str] = None,
        volume: Optional[str] = None,
        style: Optional[VoiceStyle] = None,
        use_ssml: bool = False,
    ) -> AsyncGenerator[AudioChunk, None]:
        """
        Synthesize speech with streaming (yields audio chunks).
        
        Args:
            text: Text to synthesize
            voice_name: Voice identifier
            rate: Speaking rate override
            pitch: Pitch override
            volume: Volume override
            style: Voice style
            use_ssml: Use SSML formatting
        
        Yields:
            AudioChunk objects
        
        Raises:
            SynthesisError: If synthesis fails
            TTSTimeoutError: If operation times out
        """
        logger.info(f"Streaming synthesis with voice {voice_name}: {text[:50]}...")

        # Build speech text
        speech_text = self._build_speech_text(
            text=text,
            rate=rate or self.config.SPEECH_RATE,
            pitch=pitch or self.config.SPEECH_PITCH,
            volume=volume or self.config.SPEECH_VOLUME,
            style=style,
            use_ssml=use_ssml,
        )

        # Perform streaming synthesis with retries
        for attempt in range(self.config.RETRY_COUNT + 1):
            try:
                async with self._lock:
                    self._active_syntheses += 1

                try:
                    sequence = 0
                    async for chunk in self._do_synthesize_stream(voice_name, speech_text):
                        audio_chunk = AudioChunk(
                            sequence=sequence,
                            data=chunk,
                            size_bytes=len(chunk),
                            is_final=False,
                        )
                        sequence += 1
                        yield audio_chunk

                    # Send final chunk
                    yield AudioChunk(
                        sequence=sequence,
                        data=b"",
                        size_bytes=0,
                        is_final=True,
                    )

                    logger.info(f"Streaming synthesis complete: {sequence} chunks")
                    return

                finally:
                    async with self._lock:
                        self._active_syntheses -= 1

            except asyncio.TimeoutError:
                if attempt == self.config.RETRY_COUNT:
                    raise TTSTimeoutError("streaming_synthesis", self.config.CONNECTION_TIMEOUT)
                logger.warning(f"Streaming timeout, retrying ({attempt + 1}/{self.config.RETRY_COUNT})")
                await asyncio.sleep(1 * (attempt + 1))

            except Exception as e:
                if attempt == self.config.RETRY_COUNT:
                    raise SynthesisError(f"Streaming synthesis failed: {e}", retryable=False)
                logger.warning(f"Streaming error, retrying ({attempt + 1}/{self.config.RETRY_COUNT}): {e}")
                await asyncio.sleep(1 * (attempt + 1))

        raise SynthesisError("Streaming synthesis failed after all retries", retryable=False)

    async def _do_synthesize(self, voice_name: str, text: str) -> bytes:
        """Perform actual synthesis (internal)."""
        communicate = edge_tts.Communicate(text, voice_name)
        
        audio_data = bytearray()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data.extend(chunk["data"])
        
        return bytes(audio_data)

    async def _do_synthesize_stream(
        self,
        voice_name: str,
        text: str,
    ) -> AsyncGenerator[bytes, None]:
        """Perform streaming synthesis (internal)."""
        communicate = edge_tts.Communicate(text, voice_name)
        
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                yield chunk["data"]

    def _build_speech_text(
        self,
        text: str,
        rate: str,
        pitch: str,
        volume: str,
        style: Optional[VoiceStyle] = None,
        use_ssml: bool = False,
    ) -> str:
        """
        Build formatted speech text with PROSODY tags.
        
        Args:
            text: Original text
            rate: Speaking rate
            pitch: Pitch adjustment
            volume: Volume level
            style: Voice style
            use_ssml: Whether text already contains SSML
        
        Returns:
            Formatted text for Edge TTS
        """
        if use_ssml:
            return text

        # Build prosody attributes
        prosody_attrs = []
        if rate and rate != "+0%":
            prosody_attrs.append(f'rate="{rate}"')
        if pitch and pitch != "+0Hz":
            prosody_attrs.append(f'pitch="{pitch}"')
        if volume and volume != "+0%":
            prosody_attrs.append(f'volume="{volume}"')

        # Wrap in prosody tags if needed
        if prosody_attrs:
            prosody_str = " ".join(prosody_attrs)
            text = f'<prosody {prosody_str}>{text}</prosody>'

        # Wrap in style tags if needed
        if style and style != VoiceStyle.NEUTRAL:
            text = f'<mstts:express-as style="{style.value}">{text}</mstts:express-as>'

        return text

    def _build_ssml(
        self,
        text: str,
        voice_name: str,
        rate: str,
        pitch: str,
        volume: str,
        style: Optional[VoiceStyle] = None,
    ) -> str:
        """
        Build complete SSML document.
        
        Args:
            text: Text content
            voice_name: Voice identifier
            rate: Speaking rate
            pitch: Pitch adjustment
            volume: Volume level
            style: Voice style
        
        Returns:
            Complete SSML string
        """
        # Extract locale from voice name
        locale = voice_name.split("-", 2)[:2]
        locale_str = "-".join(locale) if len(locale) == 2 else "en-US"

        # Build inner content
        content = self._build_speech_text(text, rate, pitch, volume, style, use_ssml=False)

        # Build SSML
        ssml = f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis"
                   xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="{locale_str}">
                   <voice name="{voice_name}">
                       {content}
                   </voice>
               </speak>'''

        return ssml

    async def test_connection(self) -> bool:
        """
        Test connection to Edge TTS service.
        
        Returns:
            True if connection successful
        """
        try:
            await asyncio.wait_for(
                self._do_synthesize("en-US-AriaNeural", "Test"),
                timeout=5,
            )
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

    def get_active_syntheses(self) -> int:
        """Get count of active synthesis operations."""
        return self._active_syntheses

    async def health_check(self) -> dict:
        """
        Perform health check.
        
        Returns:
            Health status dictionary
        """
        is_healthy = await self.test_connection()
        
        return {
            "provider": "edge_tts",
            "available": is_healthy,
            "active_syntheses": self._active_syntheses,
            "max_retries": self.config.RETRY_COUNT,
            "timeout": self.config.CONNECTION_TIMEOUT,
        }
