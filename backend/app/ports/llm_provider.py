"""
LLM Provider port.

Defines the abstract interface all LLM adapters must implement.
The application core ONLY depends on this interface — never on a concrete SDK.
Swapping providers (Gemini → Ollama → OpenAI) requires zero changes to business logic.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Optional


# ---------------------------------------------------------------------------
# Supporting data classes
# ---------------------------------------------------------------------------

@dataclass
class ToolDefinition:
    """Defines a callable tool/function the LLM can invoke."""
    name: str
    description: str
    parameters: dict[str, Any]          # JSON Schema object


@dataclass
class ToolCall:
    """A tool invocation requested by the LLM."""
    tool_name: str
    arguments: dict[str, Any]
    call_id: str


@dataclass
class TokenUsage:
    """Token consumption for a single LLM request."""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@dataclass
class LLMConfig:
    """
    Configuration for a single LLM request.
    Defaults are tuned for question generation; callers override per use-case.
    """
    temperature: float = 0.7
    max_tokens: int = 1024
    json_mode: bool = False                         # request structured JSON output
    stream: bool = False
    tools: Optional[list[ToolDefinition]] = None
    stop_sequences: Optional[list[str]] = None
    top_p: Optional[float] = None
    extra: dict[str, Any] = field(default_factory=dict)  # provider-specific overrides


@dataclass
class LLMResponse:
    """Structured response from an LLM call."""
    content: str
    usage: TokenUsage
    model: str
    latency_ms: float
    finish_reason: str = "stop"                     # "stop" | "max_tokens" | "tool_call"
    tool_calls: Optional[list[ToolCall]] = None


# ---------------------------------------------------------------------------
# Preset configs (callers import these — no magic numbers in business logic)
# ---------------------------------------------------------------------------

QUESTION_GENERATION_CONFIG = LLMConfig(temperature=0.7, max_tokens=256, stream=True)
SCORING_CONFIG             = LLMConfig(temperature=0.1, max_tokens=512, json_mode=True)
EVALUATION_CONFIG          = LLMConfig(temperature=0.1, max_tokens=1024, json_mode=True)
REPORT_CONFIG              = LLMConfig(temperature=0.2, max_tokens=4096, json_mode=True)
TOPIC_PLAN_CONFIG          = LLMConfig(temperature=0.3, max_tokens=512, json_mode=True)
SUMMARY_CONFIG             = LLMConfig(temperature=0.2, max_tokens=400)


# ---------------------------------------------------------------------------
# Port (Abstract Base Class)
# ---------------------------------------------------------------------------

class LLMProvider(ABC):
    """
    Abstract interface for all LLM providers.

    Performance budget (from SDS):
      - Prompt construction:  ≤ 100 ms   (caller responsibility)
      - Time to first token:  ≤ 700 ms
      - Average response:     ≤ 2,000 ms

    All methods are async to support non-blocking I/O.
    """

    # -----------------------------------------------------------------------
    # Core generation
    # -----------------------------------------------------------------------

    @abstractmethod
    async def generate(self, prompt: str, config: LLMConfig) -> LLMResponse:
        """
        Generate a complete response from a prompt.

        Args:
            prompt: Fully assembled prompt string.
            config: Request configuration.

        Returns:
            LLMResponse with content, usage, and metadata.

        Raises:
            LLMTimeoutException: Request exceeded timeout.
            LLMRateLimitException: Provider rate limit hit.
            LLMQuotaExceededException: Account quota exhausted.
            LLMInvalidResponseException: Response could not be parsed.
        """
        raise NotImplementedError

    @abstractmethod
    async def stream_generate(
        self, prompt: str, config: LLMConfig
    ) -> AsyncIterator[str]:
        """
        Stream response tokens as they are generated.

        Yields individual text tokens. Caller collects for full response.
        First token must arrive within PERF_LLM_FIRST_TOKEN_MS budget.
        """
        raise NotImplementedError
        yield  # make this an async generator

    @abstractmethod
    async def structured_generate(
        self, prompt: str, schema: dict[str, Any], config: LLMConfig
    ) -> dict[str, Any]:
        """
        Generate a structured JSON response conforming to a JSON Schema.

        Uses provider-native JSON mode (Gemini response_mime_type,
        OpenAI response_format, or prompt-based for Ollama).

        Raises:
            LLMInvalidResponseException: Output does not match schema.
        """
        raise NotImplementedError

    # -----------------------------------------------------------------------
    # Tool / Function calling
    # -----------------------------------------------------------------------

    @abstractmethod
    async def function_call(
        self,
        prompt: str,
        tools: list[ToolDefinition],
        config: LLMConfig,
    ) -> ToolCall:
        """
        Invoke the LLM with tool definitions; return the selected tool call.

        For providers without native function calling (e.g. Ollama),
        implement via prompt engineering and parse the response.
        """
        raise NotImplementedError

    # -----------------------------------------------------------------------
    # Embeddings
    # -----------------------------------------------------------------------

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """
        Generate a dense vector embedding for semantic similarity.
        Used for question deduplication and context retrieval (future).
        """
        raise NotImplementedError

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts in a single request."""
        raise NotImplementedError

    # -----------------------------------------------------------------------
    # Provider metadata
    # -----------------------------------------------------------------------

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return the provider identifier (e.g. 'gemini', 'ollama')."""
        raise NotImplementedError

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the model identifier being used."""
        raise NotImplementedError

    @abstractmethod
    def supports_streaming(self) -> bool:
        """True if the provider supports token streaming."""
        raise NotImplementedError

    @abstractmethod
    def supports_function_calling(self) -> bool:
        """True if the provider has native function/tool calling."""
        raise NotImplementedError

    @abstractmethod
    def get_max_context_tokens(self) -> int:
        """Return the maximum context window size in tokens."""
        raise NotImplementedError
