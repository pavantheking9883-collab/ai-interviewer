"""
Codec Abstraction - Part 5

Interface-based codec support for extensibility.
Supports PCM16, PCM32 with preparation for Opus and others.
No codec-specific logic outside adapters.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

from .protocol import AudioCodec


@dataclass
class CodecInfo:
    """Metadata about a codec."""

    codec: AudioCodec
    name: str
    description: str
    bits_per_sample: int
    is_lossy: bool  # True for lossy codecs like Opus
    supported_sample_rates: list[int]
    max_channels: int


class ICodec(ABC):
    """
    Abstract interface for audio codec operations.
    Implementations handle codec-specific encoding/decoding.
    """

    @property
    @abstractmethod
    def codec_type(self) -> AudioCodec:
        """Get codec type identifier."""
        pass

    @property
    @abstractmethod
    def info(self) -> CodecInfo:
        """Get codec metadata."""
        pass

    @abstractmethod
    def validate_frame(self, frame_data: bytes, sample_rate: int, channels: int) -> bool:
        """
        Validate frame data for this codec.

        Args:
            frame_data: Raw audio frame bytes
            sample_rate: Sample rate in Hz
            channels: Number of channels

        Returns:
            True if frame is valid for this codec
        """
        pass

    @abstractmethod
    def get_frame_size_bytes(self, sample_rate: int, channels: int, duration_ms: int) -> int:
        """
        Calculate expected frame size for given parameters.

        Args:
            sample_rate: Sample rate in Hz
            channels: Number of channels
            duration_ms: Frame duration in milliseconds

        Returns:
            Expected frame size in bytes
        """
        pass

    @abstractmethod
    async def encode(self, pcm_data: bytes, **options: Any) -> bytes:
        """
        Encode PCM data to this codec format.

        Args:
            pcm_data: Raw PCM audio data
            **options: Codec-specific encoding options

        Returns:
            Encoded audio data

        Raises:
            ValueError: If encoding fails
        """
        pass

    @abstractmethod
    async def decode(self, encoded_data: bytes, **options: Any) -> bytes:
        """
        Decode from this codec format to PCM.

        Args:
            encoded_data: Encoded audio data
            **options: Codec-specific decoding options

        Returns:
            PCM audio data

        Raises:
            ValueError: If decoding fails
        """
        pass


class PCM16Codec(ICodec):
    """PCM 16-bit signed codec (no encoding, raw format)."""

    @property
    def codec_type(self) -> AudioCodec:
        return AudioCodec.PCM16

    @property
    def info(self) -> CodecInfo:
        return CodecInfo(
            codec=AudioCodec.PCM16,
            name="PCM 16-bit",
            description="Raw PCM 16-bit signed little-endian",
            bits_per_sample=16,
            is_lossy=False,
            supported_sample_rates=[8000, 16000, 44100, 48000, 96000],
            max_channels=8,
        )

    def validate_frame(self, frame_data: bytes, sample_rate: int, channels: int) -> bool:
        """Validate PCM16 frame."""
        # PCM16 frames must have even number of bytes (16 bits per sample)
        if len(frame_data) % 2 != 0:
            return False

        # Check sample rate is supported
        if sample_rate not in self.info.supported_sample_rates:
            return False

        # Check channels
        if not (1 <= channels <= self.info.max_channels):
            return False

        return True

    def get_frame_size_bytes(
        self, sample_rate: int, channels: int, duration_ms: int
    ) -> int:
        """Calculate PCM16 frame size."""
        # samples = sample_rate * (duration_ms / 1000) * channels
        # bytes = samples * 2 (16 bits per sample)
        return int((sample_rate * channels * duration_ms * 2) / 1000)

    async def encode(self, pcm_data: bytes, **options: Any) -> bytes:
        """PCM16 is already raw format, return as-is."""
        return pcm_data

    async def decode(self, encoded_data: bytes, **options: Any) -> bytes:
        """PCM16 is already raw format, return as-is."""
        return encoded_data


class PCM32Codec(ICodec):
    """PCM 32-bit float codec."""

    @property
    def codec_type(self) -> AudioCodec:
        return AudioCodec.PCM32

    @property
    def info(self) -> CodecInfo:
        return CodecInfo(
            codec=AudioCodec.PCM32,
            name="PCM 32-bit Float",
            description="Raw PCM 32-bit float",
            bits_per_sample=32,
            is_lossy=False,
            supported_sample_rates=[8000, 16000, 44100, 48000, 96000],
            max_channels=8,
        )

    def validate_frame(self, frame_data: bytes, sample_rate: int, channels: int) -> bool:
        """Validate PCM32 frame."""
        # PCM32 frames must have size divisible by 4 (32 bits per sample)
        if len(frame_data) % 4 != 0:
            return False

        # Check sample rate
        if sample_rate not in self.info.supported_sample_rates:
            return False

        # Check channels
        if not (1 <= channels <= self.info.max_channels):
            return False

        return True

    def get_frame_size_bytes(
        self, sample_rate: int, channels: int, duration_ms: int
    ) -> int:
        """Calculate PCM32 frame size."""
        # samples = sample_rate * (duration_ms / 1000) * channels
        # bytes = samples * 4 (32 bits per sample)
        return int((sample_rate * channels * duration_ms * 4) / 1000)

    async def encode(self, pcm_data: bytes, **options: Any) -> bytes:
        """PCM32 is already raw format, return as-is."""
        return pcm_data

    async def decode(self, encoded_data: bytes, **options: Any) -> bytes:
        """PCM32 is already raw format, return as-is."""
        return encoded_data


class OpusCodecPlaceholder(ICodec):
    """Placeholder for Opus codec (future implementation)."""

    @property
    def codec_type(self) -> AudioCodec:
        return AudioCodec.OPUS

    @property
    def info(self) -> CodecInfo:
        return CodecInfo(
            codec=AudioCodec.OPUS,
            name="Opus",
            description="Opus lossy audio codec (future)",
            bits_per_sample=16,  # Opus typically outputs 16-bit
            is_lossy=True,
            supported_sample_rates=[8000, 12000, 16000, 24000, 48000],
            max_channels=2,
        )

    def validate_frame(self, frame_data: bytes, sample_rate: int, channels: int) -> bool:
        """Validate Opus frame."""
        raise NotImplementedError("Opus codec not yet implemented")

    def get_frame_size_bytes(
        self, sample_rate: int, channels: int, duration_ms: int
    ) -> int:
        """Calculate Opus frame size (variable)."""
        raise NotImplementedError("Opus codec not yet implemented")

    async def encode(self, pcm_data: bytes, **options: Any) -> bytes:
        """Encode to Opus (not implemented)."""
        raise NotImplementedError("Opus codec not yet implemented")

    async def decode(self, encoded_data: bytes, **options: Any) -> bytes:
        """Decode from Opus (not implemented)."""
        raise NotImplementedError("Opus codec not yet implemented")


class CodecRegistry:
    """Registry of available codecs."""

    def __init__(self):
        """Initialize with default codecs."""
        self._codecs: Dict[AudioCodec, ICodec] = {}
        self._register_default_codecs()

    def _register_default_codecs(self) -> None:
        """Register built-in codecs."""
        self.register(PCM16Codec())
        self.register(PCM32Codec())
        self.register(OpusCodecPlaceholder())  # Placeholder for future

    def register(self, codec: ICodec) -> None:
        """Register a codec implementation."""
        self._codecs[codec.codec_type] = codec

    def get_codec(self, codec_type: AudioCodec) -> Optional[ICodec]:
        """Get codec implementation."""
        return self._codecs.get(codec_type)

    def list_codecs(self) -> list[CodecInfo]:
        """List all registered codecs."""
        return [codec.info for codec in self._codecs.values()]

    def supports_codec(self, codec_type: AudioCodec) -> bool:
        """Check if codec is supported."""
        codec = self._codecs.get(codec_type)
        if codec is None:
            return False
        # Check if not placeholder (raises NotImplementedError)
        try:
            codec.get_frame_size_bytes(16000, 1, 20)
            return True
        except NotImplementedError:
            return False


# Global codec registry (singleton)
_codec_registry: Optional[CodecRegistry] = None


def get_codec_registry() -> CodecRegistry:
    """Get or create the global codec registry."""
    global _codec_registry
    if _codec_registry is None:
        _codec_registry = CodecRegistry()
    return _codec_registry
