"""Ollama LLM adapter — stub. Full implementation: Phase 9."""
from __future__ import annotations

from typing import Any, AsyncIterator

from app.ports.llm_provider import LLMConfig, LLMProvider, LLMResponse, ToolCall, ToolDefinition


class OllamaAdapter(LLMProvider):
    """
    Ollama adapter for self-hosted models (Qwen, Llama, Mistral).
    Uses Ollama REST API at OLLAMA_BASE_URL.
    JSON mode: format='json' in request body.
    Function calling: prompt-based emulation (no native support).
    """

    def __init__(self, base_url: str, model: str = "qwen2.5:14b") -> None:
        self._base_url = base_url
        self._model = model

    async def generate(self, prompt: str, config: LLMConfig) -> LLMResponse:
        raise NotImplementedError("OllamaAdapter — implemented in Phase 9")

    async def stream_generate(self, prompt: str, config: LLMConfig) -> AsyncIterator[str]:
        raise NotImplementedError("OllamaAdapter — implemented in Phase 9")
        yield

    async def structured_generate(self, prompt: str, schema: dict[str, Any], config: LLMConfig) -> dict[str, Any]:
        raise NotImplementedError("OllamaAdapter — implemented in Phase 9")

    async def function_call(self, prompt: str, tools: list[ToolDefinition], config: LLMConfig) -> ToolCall:
        raise NotImplementedError("OllamaAdapter — implemented in Phase 9")

    async def embed(self, text: str) -> list[float]:
        raise NotImplementedError("OllamaAdapter — implemented in Phase 9")

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("OllamaAdapter — implemented in Phase 9")

    def get_provider_name(self) -> str:
        return "ollama"

    def get_model_name(self) -> str:
        return self._model

    def supports_streaming(self) -> bool:
        return True

    def supports_function_calling(self) -> bool:
        return False  # emulated via prompt engineering

    def get_max_context_tokens(self) -> int:
        return 32_768  # varies by model
