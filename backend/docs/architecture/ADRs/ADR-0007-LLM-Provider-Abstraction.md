# ADR-0007: LLM Provider Abstraction Layer

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team, CTO  

## Context

This is the most critical architectural decision in the project. The choice of LLM provider affects cost, quality, privacy, latency, and vendor lock-in. The AI landscape evolves rapidly — a model that is best-in-class today (Gemini 2.0 Flash) may be superseded in 6 months by Qwen, Llama 4, Mistral Large, or a new provider entirely.

We must architect the system so that **changing LLM providers requires zero changes to business logic** — only configuration changes.

## Decision

Implement a **Provider Abstraction Layer** via the `LLMProvider` protocol interface and factory pattern.

The entire application (orchestrator, scoring engine, feedback engine, prompt builder, resume parser) calls only `LLMProvider` methods. No direct SDK imports outside `app/adapters/llm/`.

## LLMProvider Interface Contract

```python
# app/ports/llm_provider.py

class LLMProvider(Protocol):
    # Question generation, conversation
    async def generate(self, prompt: str, config: LLMConfig) -> LLMResponse: ...
    async def stream_generate(self, prompt: str, config: LLMConfig) -> AsyncIterator[str]: ...

    # Structured output (scoring, evaluation, reports)
    async def structured_generate(self, prompt: str, schema: dict, config: LLMConfig) -> dict: ...

    # Tool/Function calling (future: dynamic actions)
    async def function_call(self, prompt: str, tools: List[ToolDefinition], config: LLMConfig) -> ToolCall: ...

    # Semantic search (future: RAG on question bank)
    async def embed(self, text: str) -> List[float]: ...
    async def embed_batch(self, texts: List[str]) -> List[List[float]]: ...

    # Metadata
    def get_provider_name(self) -> str: ...
    def get_model_name(self) -> str: ...
    def supports_streaming(self) -> bool: ...
    def supports_function_calling(self) -> bool: ...
    def get_max_context_tokens(self) -> int: ...
```

## Provider Registry

```python
# app/adapters/llm/llm_factory.py

LLM_REGISTRY = {
    "gemini": GeminiAdapter,   # Google Gemini 2.0 Flash (default)
    "openai": OpenAIAdapter,   # OpenAI GPT-4o / Azure OpenAI
    "ollama": OllamaAdapter,   # Qwen, Llama, Mistral via Ollama (self-hosted)
}
```

**To switch providers: set `LLM_PROVIDER=ollama` in `.env`. Zero code changes.**

## Provider Comparison

| Provider | Cost | Privacy | Latency (first token) | Streaming | Structured Output |
|---|---|---|---|---|---|
| **Gemini 2.0 Flash** | Low | Cloud | ~400ms | ✅ | ✅ JSON mode |
| **Gemini 1.5 Pro** | Medium | Cloud | ~600ms | ✅ | ✅ JSON mode |
| **GPT-4o** | High | Cloud | ~500ms | ✅ | ✅ Tool calling |
| **Qwen 2.5 14B (Ollama)** | Free (self-host) | ✅ On-prem | ~800ms (GPU) | ✅ | ✅ via prompt |
| **Llama 3.1 8B (Ollama)** | Free (self-host) | ✅ On-prem | ~600ms (GPU) | ✅ | ⚠️ via prompt |
| **Mistral 7B (Ollama)** | Free (self-host) | ✅ On-prem | ~500ms (GPU) | ✅ | ⚠️ via prompt |

## Default Provider: Gemini 2.0 Flash

Selected as default because:
1. Best cost/quality ratio for interview Q&A generation
2. Native JSON mode for structured scoring/evaluation outputs
3. 1M token context window (entire interview transcript fits)
4. Fast streaming (first token ~400ms)
5. No infrastructure to manage

## LLM Config Presets

Temperature and token settings vary by use case:

```python
class LLMConfigBuilder:
    for_question_generation()  # temperature=0.7, stream=True
    for_scoring()              # temperature=0.1, json_mode=True
    for_evaluation()           # temperature=0.1, json_mode=True
    for_report_generation()    # temperature=0.2, json_mode=True
    for_topic_planning()       # temperature=0.3, json_mode=True
    for_summary_compression()  # temperature=0.2, stream=False
```

## Resilience: Circuit Breaker + Fallback

```
LLM call
    │
    ▼
CircuitBreaker.is_open(provider)?
    │ YES → return QuestionLibraryFallback.get_question()
    │ NO  ↓
RetryHandler.execute(llm.generate, ...)
    │ success → return response
    │ all retries failed → CircuitBreaker.record_failure()
    │                    → raise LLMAllRetriesFailedException
    ▼
Orchestrator catches exception → use library fallback
```

Circuit breaker trips after 5 consecutive failures; recovers after 60s probe.

## Security Constraints

1. LLM API keys stored in AWS Secrets Manager / HashiCorp Vault — never in source code
2. `max_output_tokens` enforced per call — prevents runaway generation
3. User content wrapped in `<user_content>` delimiters — prompt injection mitigation
4. LLM output treated as plain text only — never executed or rendered as HTML
5. System prompts assembled server-side only — client cannot override

## Consequences

- **Positive**: Vendor-independent. Gemini quota issues? Switch to Ollama in 60 seconds.
- **Positive**: Privacy deployments supported from day one (Ollama path)
- **Positive**: Cost optimization by environment (cloud in prod, local in dev)
- **Negative**: `structured_generate` requires prompt-engineering for Ollama (no native JSON mode)
- **Negative**: Embedding dimensions differ between providers — plan migration if switching embed provider
