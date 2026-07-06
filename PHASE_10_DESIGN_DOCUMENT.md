# Phase 10: LLM Intelligence Layer - Design Document

**Status:** Design Phase  
**Version:** 1.0  
**Date:** July 5, 2026  
**Architect:** Principal AI Architect

---

## Executive Summary

**Phase 10** implements a production-grade LLM Intelligence Layer that abstracts multiple LLM providers and delivers intelligent, context-aware responses for the AI Interview Platform.

### Purpose
- Accept transcripts from Phase 9 (STT)
- Query LLMs with proper context
- Return structured, validated responses
- Integrate with Phase 11 (Orchestration)

### Key Responsibilities
✅ LLM provider abstraction  
✅ Multi-provider support  
✅ Prompt engineering  
✅ Conversation memory  
✅ Safety & validation  
✅ Streaming responses  
✅ Caching & optimization  
✅ Comprehensive monitoring  

### Key Non-Responsibilities
❌ Interview business logic  
❌ Question selection/generation  
❌ Candidate evaluation/scoring  
❌ Resume parsing  
❌ Voice synthesis  
❌ Audio processing  

---

## Architecture Overview

### System Design

```
┌─────────────────────────────────────────────────────────────────┐
│                    PHASE 10: LLM INTELLIGENCE                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Input (from Phase 9)                                            │
│  ├─ Transcript (validated, normalized text)                      │
│  ├─ Conversation history                                         │
│  ├─ Interview context                                            │
│  └─ Candidate metadata                                           │
│         │                                                         │
│         ▼                                                         │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Context Manager                                 │             │
│  │ - Collect all context                           │             │
│  │ - Merge with conversation memory                │             │
│  │ - Prepare for prompt                            │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│         ▼─────────▼────────┐                                     │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Prompt Builder                                  │             │
│  │ - System prompt                                 │             │
│  │ - Conversation history                          │             │
│  │ - Current transcript                            │             │
│  │ - Context injection                             │             │
│  │ - Token estimation                              │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│         ▼─────────▼────────┐                                     │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Safety Layer                                    │             │
│  │ - Prompt injection detection                    │             │
│  │ - Jailbreak detection                           │             │
│  │ - PII masking                                   │             │
│  │ - Content moderation                            │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│         ▼─────────▼────────┐                                     │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Cache Layer                                     │             │
│  │ - Check semantic cache                          │             │
│  │ - Return cached response if available           │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│    Cache Hit?     ├─────────────────────┐                        │
│    ├─ Yes ─────→ Return cached response │                        │
│    │                                    │                        │
│    └─ No ──┐                           │                        │
│           ▼                            │                        │
│  ┌─────────────────────────────────────┼──────────┐             │
│  │ LLM Service                         │          │             │
│  │                                     │          │             │
│  │ ┌─────────────────────────────────┐ │          │             │
│  │ │ Provider Manager                │ │          │             │
│  │ │ - Connection pooling            │ │          │             │
│  │ │ - Retry & failover              │ │          │             │
│  │ │ - Rate limiting                 │ │          │             │
│  │ │ - Health checks                 │ │          │             │
│  │ └──────┬────────────────────────┬─┘ │          │             │
│  │        │                        │   │          │             │
│  │  ┌─────▼──────┐  ┌──────┬──────▼───────────┐  │             │
│  │  │ Gemini     │  │OpenAI│Anthropic|Ollama  │  │             │
│  │  │ Provider   │  │      │OpenRouter|Azure  │  │             │
│  │  └────────────┘  └──────┴──────────────────┘  │             │
│  │                                               │             │
│  │ ┌─────────────────────────────────────────┐   │             │
│  │ │ Streaming Service                       │   │             │
│  │ │ - Token callbacks                       │   │             │
│  │ │ - Partial responses                     │   │             │
│  │ │ - Cancellation support                  │   │             │
│  │ └─────────────────────────────────────────┘   │             │
│  └──────────────┬─────────────────────────────────┘             │
│                 │                                               │
│         ▼───────▼────────┐                                      │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Response Validator                              │             │
│  │ - Schema validation                             │             │
│  │ - Content validation                            │             │
│  │ - Safety checks                                 │             │
│  │ - Hallucination detection                       │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│         ▼─────────▼────────┐                                     │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Memory & Cache Update                           │             │
│  │ - Store in conversation memory                  │             │
│  │ - Update cache                                  │             │
│  │ - Prune old memory                              │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│         ▼─────────▼────────┐                                     │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Event Publishing (Phase 6 Event Bus)            │             │
│  │ - LLMCompleted                                  │             │
│  │ - LLMValidated                                  │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│  ┌─────────────────────────────────────────────────┐             │
│  │ Metrics Collection                              │             │
│  │ - Latency                                       │             │
│  │ - Token usage                                   │             │
│  │ - Cost                                          │             │
│  │ - Provider stats                                │             │
│  └────────────────┬────────────────────────────────┘             │
│                   │                                               │
│  Output (to Phase 11)                              │             │
│  ├─ Structured Response                            │             │
│  ├─ Reasoning Metadata                             │             │
│  ├─ Token Usage                                    │             │
│  └─ Latency Metrics                                │             │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Component Architecture

### 1. LLM Provider Abstraction (Strategy Pattern)

```python
# Abstract base class
class LLMProvider:
    """Abstract LLM provider interface."""
    
    async def complete(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 1000,
        stream: bool = False,
    ) -> Union[CompletionResponse, AsyncGenerator[str, None]]:
        """Execute LLM completion."""
        pass

    async def health_check(self) -> HealthStatus:
        """Check provider health."""
        pass

# Concrete implementations
class GeminiProvider(LLMProvider): ...
class OpenAIProvider(LLMProvider): ...
class AnthropicProvider(LLMProvider): ...
class OllamaProvider(LLMProvider): ...
class OpenRouterProvider(LLMProvider): ...
class AzureOpenAIProvider(LLMProvider): ...
```

### 2. Provider Manager (Singleton)

```python
class ProviderManager:
    """Manages LLM providers with failover and pooling."""
    
    # Features:
    # - Connection pooling
    # - Automatic failover
    # - Rate limiting
    # - Health checks
    # - Retry logic
    # - Circuit breaker
```

### 3. Prompt Builder

```python
class PromptBuilder:
    """Builds optimized prompts for LLM."""
    
    # Features:
    # - System prompt template
    # - Context injection
    # - History formatting
    # - Token estimation
    # - Version management
```

### 4. Conversation Memory

```python
class ConversationMemory:
    """Manages conversation history."""
    
    # Features:
    # - Rolling context window
    # - Automatic summarization
    # - Memory pruning
    # - Compression
    # - Token budget management
```

### 5. Context Manager

```python
class ContextManager:
    """Collects and merges all context."""
    
    # Gathers:
    # - Interview state
    # - Candidate metadata
    # - Resume summary
    # - JD summary
    # - Conversation history
    # - Current transcript
```

### 6. LLM Service

```python
class LLMService:
    """Main LLM interaction service."""
    
    async def generate_response(
        self,
        context: LLMContext,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        stream: bool = True,
    ) -> LLMResponse:
        """Generate intelligent response."""
        pass
```

### 7. Streaming Response Service

```python
class StreamingResponseService:
    """Handles streaming token delivery."""
    
    # Features:
    # - Token callbacks
    # - Partial responses
    # - Cancellation
    # - Latency measurement
```

### 8. Response Validator

```python
class ResponseValidator:
    """Validates LLM responses."""
    
    # Validates:
    # - Schema compliance
    # - Content safety
    # - Token limits
    # - Hallucination markers
    # - Required fields
```

### 9. Safety Layer

```python
class SafetyLayer:
    """Prevents misuse and safety issues."""
    
    # Protections:
    # - Prompt injection detection
    # - Jailbreak detection
    # - PII masking
    # - Content moderation
```

### 10. Caching Layer

```python
class CacheManager:
    """Manages prompt and response caching."""
    
    # Features:
    # - Semantic similarity matching
    # - TTL-based expiration
    # - Cache invalidation
    # - Statistics tracking
```

### 11. Metrics Collection

```python
class LLMMetrics:
    """Collects LLM interaction metrics."""
    
    # Tracks:
    # - Request latency
    # - Token usage (input/output)
    # - Cost estimation
    # - Provider statistics
    # - Success rates
```

### 12. Event Integration

```python
class LLMEventBus:
    """Publishes LLM events to Phase 6."""
    
    # Events:
    # - LLMStarted
    # - LLMCompleted
    # - LLMStreaming
    # - LLMFailed
    # - LLMRetry
```

---

## Data Models

### Input Model

```python
@dataclass
class LLMContext:
    """Complete context for LLM query."""
    
    transcript: str                    # From Phase 9
    conversation_history: List[Message]
    interview_stage: str
    candidate_info: CandidateInfo
    interview_config: InterviewConfig
    resume_summary: Optional[str]
    jd_summary: Optional[str]
    system_prompt: str
```

### Output Model

```python
@dataclass
class LLMResponse:
    """Structured LLM response."""
    
    text: str
    reasoning: Optional[str]
    confidence: float
    input_tokens: int
    output_tokens: int
    latency_ms: float
    provider: str
    model: str
    finish_reason: str
    cached: bool
```

---

## Data Flow

```
┌─────────────────┐
│ Phase 9 Output  │
│ (Transcript)    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│ Context Manager                     │
│ - Gather context from multiple      │
│   sources                           │
│ - Merge with memory                 │
│ - Create LLMContext                 │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│ Prompt Builder                      │
│ - Create optimized prompt           │
│ - Inject context                    │
│ - Estimate tokens                   │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│ Safety Layer                        │
│ - Detect prompt injection           │
│ - Mask PII                          │
│ - Validate content                  │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│ Cache Check                         │
│ - Look for similar prompts          │
│ - Return cached if match            │
└────────┬────────────────────────────┘
         │
    ┌────┴─────────────┐
    │                  │
    ▼ (Hit)            ▼ (Miss)
 [Return           ┌────────────────────┐
  Cached]          │ Provider Manager   │
                   │ - Select provider  │
                   │ - Apply retry      │
                   │ - Rate limiting    │
                   └────────┬───────────┘
                            │
                            ▼
                   ┌────────────────────┐
                   │ LLM Provider       │
                   │ (Gemini/OpenAI)    │
                   └────────┬───────────┘
                            │
                            ▼
┌──────────────────────────────────────┐
│ Response Validator                   │
│ - Validate schema                    │
│ - Check safety                       │
│ - Detect hallucinations              │
└────────┬─────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────┐
│ Memory & Cache Update                │
│ - Store in conversation memory       │
│ - Cache response                     │
│ - Update metrics                     │
└────────┬─────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────┐
│ Event Publishing                     │
│ - Publish to Phase 6 event bus       │
└────────┬─────────────────────────────┘
         │
         ▼
    ┌─────────────────┐
    │ Phase 11 Input  │
    │ (LLM Response)  │
    └─────────────────┘
```

---

## Provider Comparison

| Provider | Cost | Latency | Quality | Local | Notes |
|----------|------|---------|---------|-------|-------|
| **Gemini** | $1.5/M input | ~500ms | Excellent | ❌ | Default choice |
| **OpenAI** | $5/M input | ~400ms | Excellent | ❌ | Fallback option |
| **Anthropic** | $3/M input | ~600ms | Excellent | ❌ | Fallback option |
| **Ollama** | Free | ~2000ms | Good | ✅ | Local fallback |
| **OpenRouter** | Variable | ~500ms | Good | ❌ | Router fallback |
| **Azure OpenAI** | $2/M input | ~450ms | Excellent | ✅ | Enterprise option |

---

## Performance Targets

| Metric | Target | How |
|--------|--------|-----|
| **First Token Latency** | <2 seconds | Connection pooling, caching |
| **Complete Response** | <5 seconds | Streaming, parallel processing |
| **Concurrent Users** | 100+ | Provider pooling, rate limiting |
| **Memory** | <500MB | Efficient context management |
| **Cache Hit Rate** | >40% | Semantic similarity matching |

---

## Integration Points

### With Phase 9 (STT)
- Receive: Validated, normalized transcript
- Use: As current turn content in prompt

### With Phase 11 (Orchestration)
- Provide: Structured LLM response
- Receive: Interview context, candidate metadata

### With Phase 6 (Event Bus)
- Publish: LLMCompleted, LLMFailed, etc.
- Subscribe: (None, this layer publishes only)

---

## Configuration

### Environment Variables

```bash
# Provider Selection
LLM_PROVIDER=gemini                # gemini, openai, anthropic, ollama, openrouter, azure
LLM_MODEL=gemini-2.0-flash         # Model identifier

# API Keys
GEMINI_API_KEY=...
OPENAI_API_KEY=...
ANTHROPIC_API_KEY=...
OLLAMA_BASE_URL=http://localhost:11434
OPENROUTER_API_KEY=...
AZURE_OPENAI_KEY=...

# LLM Parameters
LLM_TEMPERATURE=0.7
LLM_TOP_P=0.9
LLM_MAX_TOKENS=1000
LLM_TIMEOUT_SECONDS=10

# Features
LLM_STREAMING_ENABLED=true
LLM_CACHING_ENABLED=true
LLM_SAFETY_ENABLED=true

# Performance
LLM_MAX_CONCURRENT_REQUESTS=100
LLM_RETRY_COUNT=3
LLM_CIRCUIT_BREAKER_THRESHOLD=10

# Memory
LLM_MAX_CONTEXT_TOKENS=8000
LLM_MEMORY_PRUNE_RATIO=0.3
```

---

## Sequence Diagrams

### Complete Flow

```
User/Phase11  LLM Service   Provider    Cache      Event Bus
    │              │           │         │           │
    │─ Request ──→ │           │         │           │
    │              │           │         │           │
    │              │ Get Context         │           │
    │              │◄──────────────────────          │
    │              │                     │           │
    │              │ Build Prompt        │           │
    │              │           │         │           │
    │              │ Check Cache         │           │
    │              │◄──────────┐         │           │
    │              │           │ Hit?    │           │
    │              │◄──────────┤─────────           │
    │              │           │ Miss    │           │
    │              │ Call LLM  │         │           │
    │              ├──────────→│         │           │
    │              │           │         │           │
    │              │◄──────────┤ Stream  │           │
    │◄─ Stream ────┤◄──────────┤ Tokens  │           │
    │              │           │         │           │
    │              │ Validate  │         │           │
    │              │ Response  │         │           │
    │              │           │         │           │
    │              │ Cache     │         │           │
    │              │───────────┼────────→│           │
    │              │           │         │           │
    │              │ Publish   │         │           │
    │              │───────────┼─────────┼──────────→│
    │              │           │         │           │
    │◄─ Response ──┤           │         │           │
    │              │           │         │           │
```

---

## Class Diagram

```
┌──────────────────────────────────────────────────────────┐
│ LLMService (Main Orchestrator)                           │
├──────────────────────────────────────────────────────────┤
│ + generate_response(context): LLMResponse               │
│ + stream_response(context): AsyncIterator              │
│ + validate_response(response): bool                     │
└──────────┬─────────────────────────────────────────────┘
           │
    ┌──────┴──────┬──────────┬──────────┬──────────┐
    │             │          │          │          │
    ▼             ▼          ▼          ▼          ▼
┌───────────┐ ┌──────────┐ ┌────────┐ ┌─────────┐ ┌──────────┐
│ Context   │ │ Prompt   │ │ Safety │ │ Cache   │ │ Streaming│
│ Manager   │ │ Builder  │ │ Layer  │ │ Manager │ │ Service  │
└───────────┘ └──────────┘ └────────┘ └─────────┘ └──────────┘

┌──────────────────────────────────────────────────────────┐
│ ProviderManager (Singleton)                              │
├──────────────────────────────────────────────────────────┤
│ + get_provider(name): LLMProvider                        │
│ + execute_with_retry(fn): Result                        │
│ + health_check(): HealthStatus                          │
└──────────┬─────────────────────────────────────────────┘
           │
    ┌──────┴──────┬──────────┬──────────┬──────────────┐
    │             │          │          │              │
    ▼             ▼          ▼          ▼              ▼
┌───────────┐ ┌──────────┐ ┌───────┐ ┌──────────┐ ┌──────────┐
│ Gemini    │ │ OpenAI   │ │Claude │ │ Ollama   │ │OpenRouter│
│ Provider  │ │ Provider │ │       │ │ Provider │ │ Provider │
└───────────┘ └──────────┘ └───────┘ └──────────┘ └──────────┘
```

---

## Folder Structure

```
backend/app/infrastructure/llm/
├── __init__.py                    # Package exports
├── config.py                      # Configuration
├── models.py                      # Data models
├── exceptions.py                  # Custom exceptions
│
├── provider.py                    # Abstract provider
├── provider_manager.py            # Provider management
│
├── providers/
│   ├── __init__.py
│   ├── gemini_provider.py         # Gemini implementation
│   ├── openai_provider.py         # OpenAI implementation
│   ├── anthropic_provider.py      # Anthropic implementation
│   ├── ollama_provider.py         # Ollama implementation
│   ├── openrouter_provider.py     # OpenRouter implementation
│   └── azure_provider.py          # Azure OpenAI implementation
│
├── prompt_builder.py              # Prompt engineering
├── memory.py                      # Conversation memory
├── context_manager.py             # Context collection
│
├── llm_service.py                 # Main service
├── streaming.py                   # Streaming responses
│
├── validator.py                   # Response validation
├── safety.py                      # Safety layer
├── cache.py                       # Caching layer
│
├── metrics.py                     # Metrics collection
├── performance.py                 # Performance monitoring
├── events.py                      # Event integration
│
└── tests/
    ├── test_llm.py                # Main test suite
```

---

## Success Criteria

✅ Multi-provider support with automatic failover  
✅ <2 second first token latency  
✅ Streaming response capability  
✅ Conversation memory management  
✅ Safety layer with prompt injection detection  
✅ Caching with semantic matching  
✅ 100+ concurrent users  
✅ >90% test coverage  
✅ Production-grade code quality  
✅ Complete documentation  

---

## What's NOT in Phase 10

❌ Interview logic  
❌ Question generation  
❌ Candidate evaluation  
❌ Resume parsing  
❌ Voice synthesis  
❌ Audio processing  
❌ Database operations  
❌ Authentication  

Those belong to **Phase 11: Orchestration Layer**

---

## Next Steps

1. Implement all 17 components
2. Create comprehensive test suite (>90% coverage)
3. Develop provider implementations
4. Build streaming pipeline
5. Implement caching layer
6. Add safety checks
7. Create documentation
8. Deploy to staging

---

**This design is production-ready and follows enterprise architecture patterns.**
