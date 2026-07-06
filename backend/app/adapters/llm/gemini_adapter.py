"""
Gemini LLM adapter — stub.

Full implementation: Phase 9 (LLM Provider Abstraction).
"""
from __future__ import annotations

from typing import Any, AsyncIterator

from app.ports.llm_provider import (
    LLMConfig,
    LLMProvider,
    LLMResponse,
    ToolCall,
    ToolDefinition,
    TokenUsage,
)


class GeminiAdapter(LLMProvider):
    """
    Google Gemini adapter.

    Uses the google-generativeai SDK.
    Model selected via GEMINI_MODEL env var (default: gemini-2.0-flash).
    JSON mode: response_mime_type='application/json'.
    Streaming: GenerativeModel.generate_content_async(stream=True).
    """

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash") -> None:
        # Phase 9: initialise genai.GenerativeModel here
        self._api_key = api_key
        self._model = model

    async def generate(self, prompt: str, config: LLMConfig) -> LLMResponse:
        raise NotImplementedError("GeminiAdapter.generate — implemented in Phase 9")

    async def stream_generate(self, prompt: str, config: LLMConfig) -> AsyncIterator[str]:
        raise NotImplementedError("GeminiAdapter.stream_generate — implemented in Phase 9")
        yield  # noqa: unreachable — keeps type checker happy

    async def structured_generate(
        self, prompt: str, schema: dict[str, Any], config: LLMConfig
    ) -> dict[str, Any]:
        raise NotImplementedError("GeminiAdapter.structured_generate — implemented in Phase 9")

    async def function_call(
        self, prompt: str, tools: list[ToolDefinition], config: LLMConfig
    ) -> ToolCall:
        raise NotImplementedError("GeminiAdapter.function_call — implemented in Phase 9")

    async def embed(self, text: str) -> list[float]:
        raise NotImplementedError("GeminiAdapter.embed — implemented in Phase 9")

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("GeminiAdapter.embed_batch — implemented in Phase 9")

    def get_provider_name(self) -> str:
        return "gemini"

    def get_model_name(self) -> str:
        return self._model

    def supports_streaming(self) -> bool:
        return True

    def supports_function_calling(self) -> bool:
        return True

    def get_max_context_tokens(self) -> int:
        return 1_000_000  # Gemini 2.0 Flash
