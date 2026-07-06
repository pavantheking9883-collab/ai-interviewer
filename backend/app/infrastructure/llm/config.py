"""
LLM Configuration - Component 13

Environment-based configuration for LLM layer.
Supports multiple providers and comprehensive settings.

Environment Variables:
  - LLM_PROVIDER (default: gemini)
  - LLM_MODEL (provider-specific)
  - API Keys for each provider
  - Temperature, Top-P, Max Tokens
  - Streaming, Caching, Safety settings
"""

import os
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class LLMConfig:
    """LLM configuration."""

    # Provider
    provider: str = "gemini"  # gemini, openai, anthropic, ollama, openrouter, azure
    model: str = "gemini-2.0-flash"

    # API Keys
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    ollama_base_url: str = "http://localhost:11434"
    openrouter_api_key: Optional[str] = None
    azure_openai_key: Optional[str] = None
    azure_openai_endpoint: Optional[str] = None

    # LLM Parameters
    temperature: float = 0.7  # 0.0-2.0
    top_p: float = 0.9  # 0.0-1.0
    max_tokens: int = 1000
    timeout_seconds: float = 10.0

    # Features
    streaming_enabled: bool = True
    caching_enabled: bool = True
    safety_enabled: bool = True

    # Performance
    max_concurrent_requests: int = 100
    retry_count: int = 3
    circuit_breaker_threshold: int = 10
    circuit_breaker_timeout: float = 60.0

    # Memory
    max_context_tokens: int = 8000
    memory_prune_ratio: float = 0.3  # Prune 30% when full

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Load configuration from environment variables."""
        return cls(
            provider=os.getenv("LLM_PROVIDER", "gemini"),
            model=os.getenv("LLM_MODEL", "gemini-2.0-flash"),
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
            azure_openai_key=os.getenv("AZURE_OPENAI_KEY"),
            azure_openai_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            top_p=float(os.getenv("LLM_TOP_P", "0.9")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "1000")),
            timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "10.0")),
            streaming_enabled=os.getenv("LLM_STREAMING_ENABLED", "true").lower() == "true",
            caching_enabled=os.getenv("LLM_CACHING_ENABLED", "true").lower() == "true",
            safety_enabled=os.getenv("LLM_SAFETY_ENABLED", "true").lower() == "true",
            max_concurrent_requests=int(os.getenv("LLM_MAX_CONCURRENT_REQUESTS", "100")),
            retry_count=int(os.getenv("LLM_RETRY_COUNT", "3")),
            circuit_breaker_threshold=int(os.getenv("LLM_CIRCUIT_BREAKER_THRESHOLD", "10")),
            max_context_tokens=int(os.getenv("LLM_MAX_CONTEXT_TOKENS", "8000")),
            memory_prune_ratio=float(os.getenv("LLM_MEMORY_PRUNE_RATIO", "0.3")),
        )

    def validate(self) -> bool:
        """Validate configuration."""
        errors = []

        # Provider validation
        valid_providers = ["gemini", "openai", "anthropic", "ollama", "openrouter", "azure"]
        if self.provider not in valid_providers:
            errors.append(f"provider must be one of {valid_providers}, got {self.provider}")

        # Temperature validation
        if not (0.0 <= self.temperature <= 2.0):
            errors.append(f"temperature must be [0.0, 2.0], got {self.temperature}")

        # Top-P validation
        if not (0.0 <= self.top_p <= 1.0):
            errors.append(f"top_p must be [0.0, 1.0], got {self.top_p}")

        # Max tokens validation
        if self.max_tokens < 1:
            errors.append(f"max_tokens must be >= 1, got {self.max_tokens}")

        # Context tokens validation
        if self.max_context_tokens < 1000:
            errors.append(f"max_context_tokens must be >= 1000, got {self.max_context_tokens}")

        # API key validation (if needed)
        if self.provider == "gemini" and not self.gemini_api_key:
            errors.append("GEMINI_API_KEY required for Gemini provider")
        elif self.provider == "openai" and not self.openai_api_key:
            errors.append("OPENAI_API_KEY required for OpenAI provider")
        elif self.provider == "anthropic" and not self.anthropic_api_key:
            errors.append("ANTHROPIC_API_KEY required for Anthropic provider")

        if errors:
            for error in errors:
                logger.error(f"Configuration error: {error}")
            return False

        logger.info(f"LLM Config validated: provider={self.provider}, model={self.model}")
        return True

    def to_dict(self) -> dict:
        """Convert to dictionary (excluding secrets)."""
        return {
            "provider": self.provider,
            "model": self.model,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
            "streaming_enabled": self.streaming_enabled,
            "caching_enabled": self.caching_enabled,
            "safety_enabled": self.safety_enabled,
            "max_concurrent_requests": self.max_concurrent_requests,
        }


# Global configuration
_llm_config: Optional[LLMConfig] = None


def get_llm_config() -> LLMConfig:
    """Get or create global LLM configuration."""
    global _llm_config
    if _llm_config is None:
        _llm_config = LLMConfig.from_env()
        if not _llm_config.validate():
            logger.warning("LLM configuration validation failed, using defaults")
            _llm_config = LLMConfig()
    return _llm_config


def set_llm_config(config: LLMConfig) -> None:
    """Set global LLM configuration."""
    global _llm_config
    _llm_config = config
    logger.info("LLM configuration updated")


def reset_llm_config() -> None:
    """Reset to environment-based configuration."""
    global _llm_config
    _llm_config = None
