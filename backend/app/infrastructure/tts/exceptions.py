"""
TTS Exceptions

Custom exception hierarchy for Text-to-Speech layer.
Provides specific exceptions for different error scenarios.
"""

from __future__ import annotations


class TTSException(Exception):
    """Base exception for TTS layer."""

    pass


class VoiceNotFoundError(TTSException):
    """Raised when requested voice is not available."""

    def __init__(self, voice_name: str):
        super().__init__(f"Voice not found: {voice_name}")
        self.voice_name = voice_name


class ProviderConnectionError(TTSException):
    """Raised when cannot connect to TTS provider."""

    def __init__(self, provider: str, reason: str):
        super().__init__(f"Failed to connect to {provider}: {reason}")
        self.provider = provider
        self.reason = reason


class SynthesisError(TTSException):
    """Raised when speech synthesis fails."""

    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


class StreamingError(TTSException):
    """Raised when audio streaming fails."""

    pass


class CacheError(TTSException):
    """Raised when cache operations fail."""

    pass


class InvalidSSMLError(TTSException):
    """Raised when SSML is invalid."""

    def __init__(self, message: str):
        super().__init__(f"Invalid SSML: {message}")


class RateLimitError(TTSException):
    """Raised when rate limit is exceeded."""

    def __init__(self, retry_after: int = 60):
        super().__init__(f"Rate limit exceeded. Retry after {retry_after} seconds")
        self.retry_after = retry_after


class TimeoutError(TTSException):
    """Raised when operation times out."""

    def __init__(self, operation: str, timeout_seconds: int):
        super().__init__(f"{operation} timed out after {timeout_seconds} seconds")
        self.operation = operation
        self.timeout_seconds = timeout_seconds
