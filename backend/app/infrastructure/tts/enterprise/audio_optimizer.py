"""
Audio Format Optimizer

Intelligently selects optimal audio codec based on use case:
  - WebRTC → Opus (low bitrate, high quality)
  - Downloads → MP3 (ubiquitous, good compression)
  - Analytics → PCM (lossless, raw)
  - Storage → OGG (open format, efficient)
  - Mobile → AAC (iOS native, efficient)
  - Archive → WAV (lossless, universal)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class AudioCodec(str, Enum):
    """Supported audio codecs."""
    
    MP3 = "mp3"
    WAV = "wav"
    PCM = "pcm"
    OGG = "ogg"
    OPUS = "opus"
    AAC = "aac"


@dataclass
class CodecProfile:
    """Codec configuration and characteristics."""
    
    codec: AudioCodec
    bitrate_kbps: int
    sample_rate_hz: int
    channels: int
    compression_ratio: float
    quality_score: float  # 0-100
    use_cases: list[str]
    mime_type: str
    file_extension: str
    encoding_time_ms_estimate: float
    decoding_time_ms_estimate: float


class AudioOptimizer:
    """
    Intelligently selects optimal audio codec.
    """
    
    def __init__(self):
        """Initialize optimizer with codec profiles."""
        self._codec_profiles = self._initialize_profiles()
        logger.info("AudioOptimizer initialized")
    
    def _initialize_profiles(self) -> dict[AudioCodec, CodecProfile]:
        """Initialize codec profiles."""
        return {
            AudioCodec.OPUS: CodecProfile(
                codec=AudioCodec.OPUS,
                bitrate_kbps=32,
                sample_rate_hz=48000,
                channels=1,
                compression_ratio=0.15,
                quality_score=90,
                use_cases=["webrtc", "streaming", "real-time"],
                mime_type="audio/opus",
                file_extension=".opus",
                encoding_time_ms_estimate=50,
                decoding_time_ms_estimate=30,
            ),
            AudioCodec.MP3: CodecProfile(
                codec=AudioCodec.MP3,
                bitrate_kbps=128,
                sample_rate_hz=44100,
                channels=2,
                compression_ratio=0.11,
                quality_score=85,
                use_cases=["downloads", "distribution", "universal"],
                mime_type="audio/mpeg",
                file_extension=".mp3",
                encoding_time_ms_estimate=100,
                decoding_time_ms_estimate=40,
            ),
            AudioCodec.AAC: CodecProfile(
                codec=AudioCodec.AAC,
                bitrate_kbps=128,
                sample_rate_hz=48000,
                channels=1,
                compression_ratio=0.12,
                quality_score=88,
                use_cases=["mobile", "ios", "streaming"],
                mime_type="audio/aac",
                file_extension=".aac",
                encoding_time_ms_estimate=80,
                decoding_time_ms_estimate=35,
            ),
            AudioCodec.OGG: CodecProfile(
                codec=AudioCodec.OGG,
                bitrate_kbps=96,
                sample_rate_hz=48000,
                channels=1,
                compression_ratio=0.08,
                quality_score=92,
                use_cases=["storage", "open_format", "archive"],
                mime_type="audio/ogg",
                file_extension=".ogg",
                encoding_time_ms_estimate=120,
                decoding_time_ms_estimate=50,
            ),
            AudioCodec.WAV: CodecProfile(
                codec=AudioCodec.WAV,
                bitrate_kbps=1411,
                sample_rate_hz=44100,
                channels=2,
                compression_ratio=1.0,
                quality_score=100,
                use_cases=["lossless", "archive", "professional"],
                mime_type="audio/wav",
                file_extension=".wav",
                encoding_time_ms_estimate=10,
                decoding_time_ms_estimate=5,
            ),
            AudioCodec.PCM: CodecProfile(
                codec=AudioCodec.PCM,
                bitrate_kbps=1411,
                sample_rate_hz=44100,
                channels=2,
                compression_ratio=1.0,
                quality_score=100,
                use_cases=["analytics", "processing", "raw"],
                mime_type="audio/pcm",
                file_extension=".pcm",
                encoding_time_ms_estimate=5,
                decoding_time_ms_estimate=5,
            ),
        }
    
    def select_codec(
        self,
        use_case: str,
        constraint: Optional[str] = None,
    ) -> CodecProfile:
        """
        Select optimal codec for use case.
        
        Args:
            use_case: Use case (webrtc, download, mobile, etc.)
            constraint: Optional constraint (quality, size, speed)
        
        Returns:
            Selected CodecProfile
        """
        use_case_lower = use_case.lower()
        
        # Use-case based selection
        if use_case_lower in ['webrtc', 'streaming', 'real-time']:
            selected = AudioCodec.OPUS
        
        elif use_case_lower in ['download', 'distribution']:
            selected = AudioCodec.MP3
        
        elif use_case_lower in ['mobile', 'ios']:
            selected = AudioCodec.AAC
        
        elif use_case_lower in ['storage', 'archive']:
            selected = AudioCodec.OGG
        
        elif use_case_lower in ['lossless', 'professional']:
            selected = AudioCodec.WAV
        
        elif use_case_lower in ['analytics', 'raw']:
            selected = AudioCodec.PCM
        
        else:
            selected = AudioCodec.MP3  # Default fallback
        
        # Apply constraints
        if constraint:
            constraint_lower = constraint.lower()
            
            if constraint_lower == 'quality':
                # Find highest quality codec
                selected = max(
                    self._codec_profiles.keys(),
                    key=lambda c: self._codec_profiles[c].quality_score,
                )
            
            elif constraint_lower == 'size':
                # Find best compression
                selected = min(
                    self._codec_profiles.keys(),
                    key=lambda c: self._codec_profiles[c].compression_ratio,
                )
            
            elif constraint_lower == 'speed':
                # Find fastest codec
                selected = min(
                    self._codec_profiles.keys(),
                    key=lambda c: self._codec_profiles[c].encoding_time_ms_estimate,
                )
        
        profile = self._codec_profiles[selected]
        
        logger.info(
            f"Selected codec: {profile.codec.value} "
            f"({profile.bitrate_kbps}kbps, quality={profile.quality_score})"
        )
        
        return profile
    
    def get_profile(self, codec: AudioCodec) -> CodecProfile:
        """Get codec profile."""
        return self._codec_profiles[codec]
    
    def list_codecs(self) -> list[CodecProfile]:
        """List all available codecs."""
        return list(self._codec_profiles.values())
    
    def estimate_file_size(
        self,
        duration_seconds: float,
        codec: AudioCodec,
    ) -> int:
        """
        Estimate file size for audio.
        
        Args:
            duration_seconds: Audio duration
            codec: Target codec
        
        Returns:
            Estimated file size in bytes
        """
        profile = self._codec_profiles[codec]
        bytes_per_second = (profile.bitrate_kbps * 1000) / 8
        return int(bytes_per_second * duration_seconds)


# Global optimizer singleton
_audio_optimizer: Optional[AudioOptimizer] = None


def get_audio_optimizer() -> AudioOptimizer:
    """Get global audio optimizer singleton."""
    global _audio_optimizer
    if _audio_optimizer is None:
        _audio_optimizer = AudioOptimizer()
    return _audio_optimizer
