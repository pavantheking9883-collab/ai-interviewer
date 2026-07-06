"""
Ports layer — abstract interfaces for all I/O boundaries.

The application core ONLY imports from this package.
Concrete implementations live in app.adapters.
"""

from app.ports.cache_provider import CacheProvider
from app.ports.event_bus import EventBus, EventHandler
from app.ports.llm_provider import (
    LLMConfig,
    LLMProvider,
    LLMResponse,
    EVALUATION_CONFIG,
    QUESTION_GENERATION_CONFIG,
    REPORT_CONFIG,
    SCORING_CONFIG,
    SUMMARY_CONFIG,
    TOPIC_PLAN_CONFIG,
    ToolCall,
    ToolDefinition,
    TokenUsage,
)
from app.ports.stt_provider import STTProvider, Transcript, TranscriptChunk, WordTimestamp
from app.ports.storage_provider import StorageProvider, StorageObject
from app.ports.tts_provider import TTSProvider, VoiceInfo
from app.ports.vad_provider import VADProvider, VADResult, VADState

__all__ = [
    "LLMProvider", "LLMConfig", "LLMResponse", "ToolCall", "ToolDefinition",
    "TokenUsage", "QUESTION_GENERATION_CONFIG", "SCORING_CONFIG",
    "EVALUATION_CONFIG", "REPORT_CONFIG", "TOPIC_PLAN_CONFIG", "SUMMARY_CONFIG",
    "STTProvider", "Transcript", "TranscriptChunk", "WordTimestamp",
    "VADProvider", "VADResult", "VADState",
    "TTSProvider", "VoiceInfo",
    "StorageProvider", "StorageObject",
    "CacheProvider",
    "EventBus", "EventHandler",
]
