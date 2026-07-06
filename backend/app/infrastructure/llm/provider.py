"""
Abstract LLM Provider - Strategy Pattern

Defines the interface for all LLM providers.
Each provider implements specific details while maintaining common interface.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import List, Optional, AsyncGenerator, Union
from enum import Enum

logger = logging.getLogger(__name__)


class ProviderType(str, Enum):
    """Supported LLM providers."""
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    OPENROUTER = "openrouter"
    AZURE = "azure"


class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    All providers must implement this interface.
    """

    def __init__(self, provider_type: ProviderType, model: str):
        """Initialize provider."""
        self.provider_type = provider_type
        self.model = model
        self.logger = logging.getLogger(f"{__name__}.{provider_type.value}")

    @abstractmethod
    async def complete(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 1000,
        stream: bool = False,
        **kwargs,
    ) -> Union[dict, AsyncGenerator[str, None]]:
        """
        Execute completion with LLM.

        Args:
            messages: List of message dicts with role and content
            temperature: Randomness (0.0-2.0)
            top_p: Nucleus sampling (0.0-1.0)
            max_tokens: Maximum output tokens
            stream: Return streaming response if True
            **kwargs: Provider-specific arguments

        Returns:
            Dict with response or AsyncGenerator for streaming
        """
        pass

    @abstractmethod
    async def health_check(self) -> dict:
        """
        Check provider health.

        Returns:
            Dict with health status
        """
        pass

    @abstractmethod
    async def count_tokens(self, text: str) -> int:
        """
        Estimate token count for text.

        Args:
            text: Text to count tokens for

        Returns:
            Estimated token count
        """
        pass

    def __repr__(self) -> str:
        """String representation."""
        return f"{self.provider_type.value}({self.model})"
