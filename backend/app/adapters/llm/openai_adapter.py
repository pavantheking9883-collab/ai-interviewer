"""OpenAI / Azure OpenAI LLM adapter — stub. Full implementation: Phase 9."""
from __future__ import annotations

from typing import Any, AsyncIterator

from app.ports.llm_provider import LLMConfig, LLMProvider, LLMResponse, ToolCall, ToolDefinition


class OpenAIAdapter(LLMProvider):
    """Drop-in OpenAI adapter. Compatible with Azure OpenAI via OPENAI_BASE_URL override."""

    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        self._api_key = api_key
        self._model = model

    async def generate(self, prompt: str, config: LLMConfig) -> LLMResponse:
        raise NotImplementedError("OpenAIAdapter — implemented in Phase 9")

    async def stream_generate(self, prompt: str, config: LLMConfig) -> AsyncIterator[str]:
        raise NotImplementedError("OpenAIAdapter — implemented in Phase 9")
        yield

    async def structured_generate(self, prompt: str, schema: dict[str, Any], config: LLMConfig) -> dict[str, Any]:
        raise NotImplementedError("OpenAIAdapter — implemented in Phase 9")

    async def function_call(self, prompt: str, tools: list[ToolDefinition], config: LLMConfig) -> ToolCall:
        raise NotImplementedError("OpenAIAdapter — implemented in Phase 9")

    async def embed(self, text: str) -> list[float]:
        raise NotImplementedError("OpenAIAdapter — implemented in Phase 9")

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("OpenAIAdapter — implemented in Phase 9")

    def get_provider_name(self) -> str:
        return "openai"

    def get_model_name(self) -> str:
        return self._model

    def supports_streaming(self) -> bool:
        return True

    def supports_function_calling(self) -> bool:
        return True

    def get_max_context_tokens(self) -> int:
        return 128_000
