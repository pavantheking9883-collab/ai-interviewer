"""
Binary Audio Protocol - Part 1

Versioned, extensible protocol for real-time audio transport.
Supports future codec evolution without breaking compatibility.

Frame Format (binary):
  [Version:1][Type:1][Session:16][Seq:4][Timestamp:8][Codec:1][Rate:4][Channels:1][PayloadSize:4][Payload:N]
  Total header: 40 bytes
"""

import struct
from enum import IntEnum
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


# Protocol version for backward compatibility
PROTOCOL_VERSION = 1

# Frame structure magic number (for debugging and validation)
FRAME_MAGIC = 0xAFAF  # Audio Frame magic


class AudioMessageType(IntEnum):
    """Audio frame message types."""

    AUDIO_STREAM_START = 1  # Client initiates audio stream
    AUDIO_CHUNK = 2  # Audio data chunk
    AUDIO_STREAM_END = 3  # Client stops audio stream
    AUDIO_CANCEL = 4  # Cancel audio stream (error/interrupt)
    AUDIO_ACK = 5  # Server acknowledges frame receipt
    HEARTBEAT = 6  # Keep-alive/connectivity check


class AudioCodec(IntEnum):
    """Supported audio codecs.
    
    Extensible design: new codecs can be added without protocol changes.
    Values are fixed to prevent renumbering.
    """

    PCM16 = 1  # PCM 16-bit signed (current default)
    PCM32 = 2  # PCM 32-bit float
    OPUS = 3  # Opus codec (reserved for future)
    ALAW = 4  # A-law (reserved for future)
    ULAW = 5  # Mu-law (reserved for future)


class AudioSampleRate(IntEnum):
    """Supported sample rates (Hz)."""

    RATE_8000 = 8000
    RATE_16000 = 16000
    RATE_44100 = 44100
    RATE_48000 = 48000


@dataclass
class AudioFrameHeader:
    """
    Audio frame header with all metadata.
    Designed for efficient binary serialization.
    
    Total size: 40 bytes
    """

    protocol_version: int  # 1 byte - for future protocol changes
    message_type: AudioMessageType  # 1 byte - frame type
    session_id: str  # 16 bytes - UUID session identifier
    sequence_number: int  # 4 bytes - frame sequence for ordering
    timestamp: int  # 8 bytes - milliseconds since session start
    codec: AudioCodec  # 1 byte - audio codec
    sample_rate: int  # 4 bytes - Hz
    channels: int  # 1 byte - mono=1, stereo=2, etc
    payload_size: int  # 4 bytes - bytes in payload

    @staticmethod
    def header_size() -> int:
        """Fixed header size in bytes."""
        return 40

    def validate(self) -> bool:
        """Validate header values."""
        if self.protocol_version != PROTOCOL_VERSION:
            return False
        if not isinstance(self.message_type, AudioMessageType):
            return False
        if not (0 <= self.sequence_number <= 0xFFFFFFFF):
            return False
        if not (0 <= self.timestamp <= 0xFFFFFFFFFFFFFFFF):
            return False
        if not isinstance(self.codec, AudioCodec):
            return False
        if self.sample_rate not in [8000, 16000, 44100, 48000, 96000]:
            return False
        if not (1 <= self.channels <= 8):
            return False
        if not (0 <= self.payload_size <= 65536):  # Max 64KB payload
            return False
        return True

    def to_bytes(self) -> bytes:
        """Serialize header to binary format."""
        return struct.pack(
            ">BBBBBB16sIIBIBIII",
            PROTOCOL_VERSION,
            int(self.message_type),
            0,  # Reserved byte
            0,  # Reserved byte
            0,  # Reserved byte
            0,  # Reserved byte
            self.session_id.encode("utf-8")[:16].ljust(16, b"\x00"),
            self.sequence_number,
            self.timestamp,
            int(self.codec),
            self.sample_rate,
            self.channels,
            self.payload_size,
        )

    @staticmethod
    def from_bytes(data: bytes) -> Optional["AudioFrameHeader"]:
        """Deserialize header from binary format."""
        if len(data) < AudioFrameHeader.header_size():
            return None

        try:
            (
                protocol_version,
                message_type,
                _,  # reserved
                _,  # reserved
                _,  # reserved
                _,  # reserved
                session_id_bytes,
                sequence_number,
                timestamp,
                codec,
                sample_rate,
                channels,
                payload_size,
            ) = struct.unpack(">BBBBBB16sIIBIBIII", data[: AudioFrameHeader.header_size()])

            session_id = session_id_bytes.rstrip(b"\x00").decode("utf-8")

            header = AudioFrameHeader(
                protocol_version=protocol_version,
                message_type=AudioMessageType(message_type),
                session_id=session_id,
                sequence_number=sequence_number,
                timestamp=timestamp,
                codec=AudioCodec(codec),
                sample_rate=sample_rate,
                channels=channels,
                payload_size=payload_size,
            )

            if not header.validate():
                return None

            return header
        except (struct.error, ValueError, KeyError):
            return None


@dataclass
class AudioFrame:
    """
    Complete audio frame: header + payload.
    Represents a single unit of audio transport.
    """

    header: AudioFrameHeader
    payload: bytes  # Raw audio data

    def validate(self) -> bool:
        """Validate frame integrity."""
        if not self.header.validate():
            return False
        if len(self.payload) != self.header.payload_size:
            return False
        return True

    def to_bytes(self) -> bytes:
        """Serialize frame to binary format."""
        return self.header.to_bytes() + self.payload

    @staticmethod
    def from_bytes(data: bytes) -> Optional["AudioFrame"]:
        """Deserialize frame from binary format."""
        if len(data) < AudioFrameHeader.header_size():
            return None

        header = AudioFrameHeader.from_bytes(data)
        if header is None:
            return None

        expected_total = AudioFrameHeader.header_size() + header.payload_size
        if len(data) < expected_total:
            return None

        payload = data[AudioFrameHeader.header_size() : expected_total]

        frame = AudioFrame(header=header, payload=payload)

        if not frame.validate():
            return None

        return frame

    @staticmethod
    def create_start_frame(
        session_id: str,
        sequence: int,
        codec: AudioCodec = AudioCodec.PCM16,
        sample_rate: int = 16000,
        channels: int = 1,
    ) -> "AudioFrame":
        """Create AUDIO_STREAM_START frame."""
        header = AudioFrameHeader(
            protocol_version=PROTOCOL_VERSION,
            message_type=AudioMessageType.AUDIO_STREAM_START,
            session_id=session_id,
            sequence_number=sequence,
            timestamp=0,
            codec=codec,
            sample_rate=sample_rate,
            channels=channels,
            payload_size=0,
        )
        return AudioFrame(header=header, payload=b"")

    @staticmethod
    def create_chunk_frame(
        session_id: str,
        sequence: int,
        timestamp: int,
        audio_data: bytes,
        codec: AudioCodec = AudioCodec.PCM16,
        sample_rate: int = 16000,
        channels: int = 1,
    ) -> "AudioFrame":
        """Create AUDIO_CHUNK frame."""
        header = AudioFrameHeader(
            protocol_version=PROTOCOL_VERSION,
            message_type=AudioMessageType.AUDIO_CHUNK,
            session_id=session_id,
            sequence_number=sequence,
            timestamp=timestamp,
            codec=codec,
            sample_rate=sample_rate,
            channels=channels,
            payload_size=len(audio_data),
        )
        return AudioFrame(header=header, payload=audio_data)

    @staticmethod
    def create_end_frame(
        session_id: str,
        sequence: int,
        timestamp: int,
    ) -> "AudioFrame":
        """Create AUDIO_STREAM_END frame."""
        header = AudioFrameHeader(
            protocol_version=PROTOCOL_VERSION,
            message_type=AudioMessageType.AUDIO_STREAM_END,
            session_id=session_id,
            sequence_number=sequence,
            timestamp=timestamp,
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            channels=1,
            payload_size=0,
        )
        return AudioFrame(header=header, payload=b"")

    @staticmethod
    def create_cancel_frame(
        session_id: str,
        sequence: int,
        timestamp: int,
    ) -> "AudioFrame":
        """Create AUDIO_CANCEL frame."""
        header = AudioFrameHeader(
            protocol_version=PROTOCOL_VERSION,
            message_type=AudioMessageType.AUDIO_CANCEL,
            session_id=session_id,
            sequence_number=sequence,
            timestamp=timestamp,
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            channels=1,
            payload_size=0,
        )
        return AudioFrame(header=header, payload=b"")

    @staticmethod
    def create_ack_frame(
        session_id: str,
        ack_sequence: int,
    ) -> "AudioFrame":
        """Create AUDIO_ACK frame (acknowledges receipt of sequence)."""
        header = AudioFrameHeader(
            protocol_version=PROTOCOL_VERSION,
            message_type=AudioMessageType.AUDIO_ACK,
            session_id=session_id,
            sequence_number=ack_sequence,
            timestamp=0,
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            channels=1,
            payload_size=0,
        )
        return AudioFrame(header=header, payload=b"")

    @staticmethod
    def create_heartbeat_frame(session_id: str) -> "AudioFrame":
        """Create HEARTBEAT frame for keep-alive."""
        header = AudioFrameHeader(
            protocol_version=PROTOCOL_VERSION,
            message_type=AudioMessageType.HEARTBEAT,
            session_id=session_id,
            sequence_number=0,
            timestamp=0,
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            channels=1,
            payload_size=0,
        )
        return AudioFrame(header=header, payload=b"")
