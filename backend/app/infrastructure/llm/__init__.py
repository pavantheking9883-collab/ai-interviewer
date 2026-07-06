"""
LLM Intelligence Layer - Phase 10

Multi-provider LLM abstraction for AI Interview Platform.
Handles all interactions with Language Models.

Components:
  - Provider Abstraction (Strategy Pattern)
  - Provider Manager (Connection pooling, failover)
  - Prompt Builder (Optimized prompt engineering)
  - Conversation Memory (Context window management)
  - Context Manager (Merges all context sources)
  - LLM Service (Main orchestrator)
  - Streaming Service (Token-by-token delivery)
  - Response Validator (Quality assurance)
  - Safety Layer (Security & moderation)
  - Cache Manager (Prompt & response caching)
  - Metrics Collection (Performance tracking)
  - Event Integration (Phase 6 event bus)
"""

from .config import LLMConfig, get_llm_config
from .models import (
    LLMContext,
    LLMResponse,
    Message,
    MessageRole,
    CompletionResponse,
    ProviderConfig,
)
from .provider import LLMProvider, ProviderType
from .provider_manager import ProviderManager, get_provider_manager
from .prompt_builder import PromptBuilder
from .memory import ConversationMemory
from .context_manager import ContextManager
from .llm_service import LLMService
from .streaming import StreamingResponseService
from .validator import ResponseValidator, ValidationResult
from .safety import SafetyLayer
from .cache import CacheManager
from .metrics import LLMMetrics, LLMMetricsCollector, get_metrics_collector
from .performance import PerformanceMonitor, get_performance_monitor
from .events import LLMEventBus, get_llm_event_bus
from .exceptions import (
    LLMException,
    ProviderError,
    RateLimitError,
    ValidationError,
    SafetyError,
)

__all__ = [
    # Configuration
    "LLMConfig",
    "get_llm_config",
    # Models
    "LLMContext",
    "LLMResponse",
    "Message",
    "MessageRole",
    "CompletionResponse",
    "ProviderConfig",
    # Provider
    "LLMProvider",
    "ProviderType",
    "ProviderManager",
    "get_provider_manager",
    # Prompt Engineering
    "PromptBuilder",
    # Memory & Context
    "ConversationMemory",
    "ContextManager",
    # Main Service
    "LLMService",
    # Streaming
    "StreamingResponseService",
    # Validation & Safety
    "ResponseValidator",
    "ValidationResult",
    "SafetyLayer",
    # Caching
    "CacheManager",
    # Monitoring
    "LLMMetrics",
    "LLMMetricsCollector",
    "get_metrics_collector",
    "PerformanceMonitor",
    "get_performance_monitor",
    # Events
    "LLMEventBus",
    "get_llm_event_bus",
    # Exceptions
    "LLMException",
    "ProviderError",
    "RateLimitError",
    "ValidationError",
    "SafetyError",
]
