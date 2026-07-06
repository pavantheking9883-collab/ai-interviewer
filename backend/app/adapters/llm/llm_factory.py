"""
LLM Provider factory.

Returns the correct LLMProvider implementation based on the LLM_PROVIDER
environment variable. Zero application code changes required to swap providers.
"""
from __future__ import annotations

from app.config import LLMProviderName, Settings
from app.ports.llm_provider import LLMProvider
from app.shared.exceptions import AppBaseException


class LLMProviderConfigurationError(AppBaseException):
    def __init__(self, provider: str) -> None:
        super().__init__(
            f"Unknown LLM_PROVIDER: '{provider}'. "
            f"Valid options: {[p.value for p in LLMProviderName]}",
            code="LLM_PROVIDER_CONFIG_ERROR",
        )


def create_llm_provider(settings: Settings) -> LLMProvider:
    """
    Instantiate and return the configured LLM provider.

    Called once at application startup via the DI container.
    The returned instance is a singleton for the process lifetime.
    """
    # Import lazily to avoid loading unused SDKs at startup
    if settings.LLM_PROVIDER == LLMProviderName.GEMINI:
        from app.adapters.llm.gemini_adapter import GeminiAdapter
        return GeminiAdapter(
            api_key=settings.GEMINI_API_KEY.get_secret_value(),
            model=settings.GEMINI_MODEL,
        )

    if settings.LLM_PROVIDER == LLMProviderName.OLLAMA:
        from app.adapters.llm.ollama_adapter import OllamaAdapter
        return OllamaAdapter(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
        )

    if settings.LLM_PROVIDER == LLMProviderName.OPENAI:
        from app.adapters.llm.openai_adapter import OpenAIAdapter
        return OpenAIAdapter(
            api_key=settings.OPENAI_API_KEY.get_secret_value(),
            model=settings.OPENAI_MODEL,
        )

    raise LLMProviderConfigurationError(settings.LLM_PROVIDER.value)
