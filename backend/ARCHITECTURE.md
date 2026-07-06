# Architecture Documentation

## Clean Architecture Overview

This project implements **Clean Architecture** (also known as Hexagonal Architecture or Ports & Adapters) with strict separation of concerns and dependency inversion.

```
┌────────────────────────────────────────────────────────────────┐
│                                                                │
│                         External World                         │
│                                                                │
│  Client Apps, Databases, Cloud Services, AI APIs, File System  │
│                                                                │
└────────────────────────────┬───────────────────────────────────┘
                             │
┌────────────────────────────▼───────────────────────────────────┐
│                       API LAYER (app/api/)                     │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │  FastAPI Routes │ WebSocket Handlers │ Middleware       │ │
│  │  /health │ /auth │ /interview │ /ws/interview           │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────┬───────────────────────────────────┘
                             │
┌────────────────────────────▼───────────────────────────────────┐
│               INFRASTRUCTURE LAYER (app/infrastructure/)       │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │  Database │ Redis │ Repositories │ External Integrations│ │
│  │  SQLAlchemy Models │ Alembic Migrations                 │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────┬───────────────────────────────────┘
                             │
┌────────────────────────────▼───────────────────────────────────┐
│                  ADAPTER LAYER (app/adapters/)                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │  LLM Adapters │ STT Adapters │ TTS Adapters             │ │
│  │  ├─ Gemini    │ ├─ Whisper   │ ├─ Edge TTS              │ │
│  │  ├─ OpenAI    │ └─ ...       │ └─ ...                   │ │
│  │  └─ Local                                                │ │
│  │                                                          │ │
│  │  Storage Adapters │ Cache Adapters │ Event Bus          │ │
│  │  ├─ Local         │ ├─ InMemory    │ ├─ InMemory        │ │
│  │  └─ S3 (future)   │ └─ Redis       │ └─ Redis           │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────┬───────────────────────────────────┘
                             │
                             │ Implements ▲
                             │             │
┌────────────────────────────▼─────────────┴─────────────────────┐
│                  CORE LAYER (app/core/)                        │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │  Business Logic Orchestration                            │ │
│  │                                                          │ │
│  │  Interview Orchestrator │ Conversation Memory           │ │
│  │  Decision Engine        │ Prompt Builder                │ │
│  │  Evaluation Engine      │ Emotion Detector              │ │
│  │  Context Enricher       │ Resume/JD Parser              │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────┬───────────────────────────────────┘
                             │
                             │ Uses ▼
┌────────────────────────────▼───────────────────────────────────┐
│                   PORT LAYER (app/ports/)                      │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │  Interface Definitions (Abstractions / Protocols)        │ │
│  │                                                          │ │
│  │  LLMProvider │ STTProvider │ TTSProvider │ VADProvider  │ │
│  │  StorageProvider │ CacheProvider │ EventBus            │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────┬───────────────────────────────────┘
                             │
                             │ Defines contracts for ▼
┌────────────────────────────▼───────────────────────────────────┐
│                  DOMAIN LAYER (app/domain/)                    │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │  Pure Business Logic (Framework-Agnostic)                │ │
│  │                                                          │ │
│  │  Entities:                                               │ │
│  │  ├─ User │ Resume │ InterviewSession                     │ │
│  │  ├─ Question │ Answer │ Score                            │ │
│  │  └─ FeedbackItem │ Report │ Analytics                    │ │
│  │                                                          │ │
│  │  Value Objects:                                          │ │
│  │  ├─ InterviewType │ DifficultyLevel                      │ │
│  │  ├─ SessionStatus │ QuestionType                         │ │
│  │  └─ EmotionSignal │ FastPathCommand                      │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────┘

              ┌──────────────────────────────────┐
              │   SHARED LAYER (app/shared/)     │
              │  Logging │ Exceptions │ Events   │
              └──────────────────────────────────┘
```

## Dependency Rule

**All dependencies point INWARD:**

```
External World → API → Infrastructure → Adapters → Core → Ports → Domain
                                                       ▲
                                                       │
                                              All layers depend on
                                              domain abstractions
```

### Key Principles

1. **Domain has ZERO external dependencies** - Pure Python, no FastAPI, no SQLAlchemy
2. **Ports define contracts** - Abstract interfaces that outer layers must implement
3. **Adapters implement ports** - Concrete implementations of external services
4. **Core orchestrates** - Business logic uses ports, never concrete implementations
5. **Infrastructure is outermost** - Database, file system, network calls
6. **API is the entry point** - HTTP routes and WebSocket handlers

## Data Flow: Interview Request

```
┌─────────────┐
│   Client    │ User clicks "Start Interview"
└──────┬──────┘
       │ HTTP POST /api/v1/interview/start
       ▼
┌─────────────────────────────────────────────────────┐
│              API Layer                              │
│  FastAPI Router: interview_router.py                │
│  Validates request, extracts auth token             │
└──────┬──────────────────────────────────────────────┘
       │ Dependency Injection
       ▼
┌─────────────────────────────────────────────────────┐
│           Core Layer (Orchestrator)                 │
│  InterviewOrchestrator.start_interview()            │
│  ├─ Validate user permissions                       │
│  ├─ Load resume (via StorageProvider port)          │
│  ├─ Parse resume (via ResumeParser)                 │
│  ├─ Build initial context (via ContextEnricher)     │
│  ├─ Generate first question (via PromptBuilder)     │
│  └─ Save session (via Repository)                   │
└──────┬──────────────────────────────────────────────┘
       │ Calls port methods
       ▼
┌─────────────────────────────────────────────────────┐
│            Port Layer (Interfaces)                  │
│  LLMProvider.generate()                             │
│  StorageProvider.get_file()                         │
│  CacheProvider.set()                                │
└──────┬──────────────────────────────────────────────┘
       │ Implemented by adapters
       ▼
┌─────────────────────────────────────────────────────┐
│          Adapter Layer (Implementations)            │
│  GeminiAdapter.generate()                           │
│  LocalStorageAdapter.get_file()                     │
│  RedisCacheAdapter.set()                            │
└──────┬──────────────────────────────────────────────┘
       │ Calls external services
       ▼
┌─────────────────────────────────────────────────────┐
│              External Services                      │
│  Google Gemini API                                  │
│  Local File System                                  │
│  Redis Server                                       │
└─────────────────────────────────────────────────────┘
```

## Voice Pipeline Architecture

```
                    ┌─────────────────┐
                    │  User Speaking  │
                    └────────┬────────┘
                             │ Audio Stream (WebSocket)
                             ▼
                    ┌─────────────────┐
                    │  VAD Provider   │ Detects speech start/end
                    │  (WebRTC VAD)   │
                    └────────┬────────┘
                             │ Audio chunks with speech
                             ▼
                    ┌─────────────────┐
                    │  STT Provider   │ Transcribes speech
                    │ (Faster-Whisper)│
                    └────────┬────────┘
                             │ Text transcript
                             ▼
              ┌──────────────────────────────┐
              │   Conversation Memory        │ Stores context
              │   + Context Enricher         │ Retrieves history
              └──────────────┬───────────────┘
                             │ Enriched context
                             ▼
              ┌──────────────────────────────┐
              │    Prompt Builder            │ Constructs prompt
              └──────────────┬───────────────┘
                             │ Full prompt
                             ▼
              ┌──────────────────────────────┐
              │    LLM Provider (Gemini)     │ Generates response
              └──────────────┬───────────────┘
                             │ Text response
                             ▼
              ┌──────────────────────────────┐
              │    Evaluation Engine         │ Scores answer
              │    + Emotion Detector        │ Detects sentiment
              └──────────────┬───────────────┘
                             │ Response + metadata
                             ▼
              ┌──────────────────────────────┐
              │    TTS Provider (Edge TTS)   │ Synthesizes speech
              └──────────────┬───────────────┘
                             │ Audio stream
                             ▼
                    ┌─────────────────┐
                    │   WebSocket     │ Streams to client
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │ User Listening  │
                    └─────────────────┘
```

## Dependency Injection Flow

```
┌──────────────────────────────────────────────────────────────┐
│                      app/main.py                             │
│  FastAPI app initialization                                  │
│  Registers routers with dependency injection                 │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                  app/dependencies.py                         │
│  Dependency providers (FastAPI Depends)                      │
│                                                              │
│  def get_settings() -> Settings:                             │
│      return Settings()                                       │
│                                                              │
│  def get_llm_provider(settings: Settings) -> LLMProvider:    │
│      return create_llm_provider(settings.llm_provider)       │
│                                                              │
│  def get_interview_orchestrator(                             │
│      llm: LLMProvider,                                       │
│      stt: STTProvider,                                       │
│      tts: TTSProvider                                        │
│  ) -> InterviewOrchestrator:                                 │
│      return InterviewOrchestrator(llm, stt, tts)             │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│              app/adapters/*/factory.py                       │
│  Adapter factories (runtime provider selection)              │
│                                                              │
│  def create_llm_provider(provider: str) -> LLMProvider:      │
│      if provider == "gemini":                                │
│          return GeminiAdapter()                              │
│      elif provider == "openai":                              │
│          return OpenAIAdapter()                              │
│      elif provider == "local":                               │
│          return LocalLLMAdapter()                            │
│      else:                                                   │
│          raise ValueError(f"Unknown provider: {provider}")   │
└──────────────────────────────────────────────────────────────┘
```

## Event-Driven Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    Event Publishers                          │
│  InterviewOrchestrator │ EvaluationEngine │ EmotionDetector  │
└──────────────────────────┬───────────────────────────────────┘
                           │ Publishes events
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                    Event Bus (Port)                          │
│  publish(event: DomainEvent)                                 │
│  subscribe(event_type: str, handler: Callable)               │
└──────────────────────────┬───────────────────────────────────┘
                           │ Implemented by
                           ▼
┌──────────────────────────────────────────────────────────────┐
│             Event Bus Adapters                               │
│  InMemoryEventBusAdapter (Phase 0+1)                         │
│  RedisEventBusAdapter (Phase 3+)                             │
└──────────────────────────┬───────────────────────────────────┘
                           │ Notifies subscribers
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                  Event Subscribers                           │
│  AnalyticsEngine │ FeedbackEngine │ LoggingService           │
└──────────────────────────────────────────────────────────────┘

Example Events:
- InterviewStarted
- QuestionAsked
- AnswerReceived
- AnswerEvaluated
- EmotionDetected
- InterviewCompleted
- ErrorOccurred
```

## Adapter Pattern: LLM Provider Example

```
┌────────────────────────────────────────────────────────────┐
│                  Port (Interface)                          │
│                app/ports/llm_provider.py                   │
│                                                            │
│  class LLMProvider(Protocol):                              │
│      async def generate(                                   │
│          self,                                             │
│          prompt: str,                                      │
│          temperature: float = 0.7,                         │
│          max_tokens: int = 2048                            │
│      ) -> str:                                             │
│          ...                                               │
└────────────────────────────────────────────────────────────┘
                              ▲
                              │ Implements
              ┌───────────────┼───────────────┐
              │               │               │
┌─────────────▼──────┐ ┌──────▼───────┐ ┌────▼─────────────┐
│  GeminiAdapter     │ │ OpenAIAdapter│ │ LocalLLMAdapter  │
│                    │ │              │ │                  │
│ async def generate │ │ async def ... │ │ async def ...    │
│    # Call Gemini   │ │ # Call OpenAI│ │ # Call Ollama    │
│    response = ...  │ │ response = ...│ │ response = ...   │
│    return response │ │ return ...   │ │ return ...       │
└────────────────────┘ └──────────────┘ └──────────────────┘

                    Selected at runtime by factory:
              create_llm_provider(settings.llm_provider)

This allows switching between Gemini, OpenAI, or local LLM
without changing ANY business logic in the core layer!
```

## Repository Pattern (Phase 3+)

```
┌────────────────────────────────────────────────────────────┐
│                  Domain Entity                             │
│            app/domain/entities.py                          │
│                                                            │
│  @dataclass                                                │
│  class InterviewSession:                                   │
│      id: UUID                                              │
│      user_id: UUID                                         │
│      status: SessionStatus                                 │
│      # ... other fields                                    │
└────────────────────────────────────────────────────────────┘
                              ▲
                              │ Uses
┌────────────────────────────────────────────────────────────┐
│              Repository Interface (Port)                   │
│    app/infrastructure/repositories/interview_repository.py │
│                                                            │
│  class InterviewRepository(Protocol):                      │
│      async def create(self, session: InterviewSession)     │
│      async def get_by_id(self, id: UUID)                   │
│      async def update(self, session: InterviewSession)     │
│      async def delete(self, id: UUID)                      │
└────────────────────────────────────────────────────────────┘
                              ▲
                              │ Implements
┌────────────────────────────────────────────────────────────┐
│           Repository Implementation                        │
│  app/infrastructure/repositories/sqlalchemy_interview.py   │
│                                                            │
│  class SQLAlchemyInterviewRepository(InterviewRepository): │
│      def __init__(self, session: AsyncSession):            │
│          self.session = session                            │
│                                                            │
│      async def create(self, session: InterviewSession):    │
│          # Convert domain entity to SQLAlchemy model       │
│          db_model = InterviewSessionModel.from_entity(...)│
│          self.session.add(db_model)                        │
│          await self.session.commit()                       │
└────────────────────────────────────────────────────────────┘
```

## Configuration Management (12-Factor App)

```
┌────────────────────────────────────────────────────────────┐
│                  Environment Variables                     │
│                      .env file                             │
│                                                            │
│  LLM_PROVIDER=gemini                                       │
│  GOOGLE_API_KEY=abc123...                                  │
│  DATABASE_URL=postgresql+asyncpg://...                     │
│  REDIS_URL=redis://localhost:6379/0                        │
└──────────────────────────┬─────────────────────────────────┘
                           │ Loaded by
                           ▼
┌────────────────────────────────────────────────────────────┐
│              Pydantic Settings                             │
│                 app/config.py                              │
│                                                            │
│  class Settings(BaseSettings):                             │
│      llm_provider: str = "gemini"                          │
│      google_api_key: str                                   │
│      database_url: str                                     │
│      redis_url: str                                        │
│                                                            │
│      class Config:                                         │
│          env_file = ".env"                                 │
│          case_sensitive = False                            │
└──────────────────────────┬─────────────────────────────────┘
                           │ Injected into
                           ▼
┌────────────────────────────────────────────────────────────┐
│            Application Components                          │
│  Factories │ Adapters │ Core Services │ API Routes         │
└────────────────────────────────────────────────────────────┘
```

## Error Handling Strategy

```
┌────────────────────────────────────────────────────────────┐
│                Base Exception                              │
│           app/shared/exceptions.py                         │
│                                                            │
│  class AppBaseException(Exception):                        │
│      status_code: int                                      │
│      error_code: str                                       │
│      message: str                                          │
└──────────────────────────┬─────────────────────────────────┘
                           │ Inherits
              ┌────────────┼────────────┐
              │            │            │
┌─────────────▼───┐ ┌──────▼───────┐ ┌─▼──────────────────┐
│ ValidationError │ │ProviderError │ │InfrastructureError │
│  status=400     │ │  status=502  │ │  status=500        │
└─────────────────┘ └──────────────┘ └────────────────────┘

                    Caught by
                       │
                       ▼
┌────────────────────────────────────────────────────────────┐
│          Global Exception Handler                          │
│              app/api/middleware/                           │
│                                                            │
│  @app.exception_handler(AppBaseException)                  │
│  async def handle_app_exception(request, exc):             │
│      return JSONResponse(                                  │
│          status_code=exc.status_code,                      │
│          content={                                         │
│              "error_code": exc.error_code,                 │
│              "message": exc.message,                       │
│              "correlation_id": request.state.correlation_id│
│          }                                                 │
│      )                                                     │
└────────────────────────────────────────────────────────────┘
```

## Logging Architecture

```
┌────────────────────────────────────────────────────────────┐
│                  Structured Logger                         │
│              app/shared/logging.py                         │
│                                                            │
│  import structlog                                          │
│                                                            │
│  logger = structlog.get_logger()                           │
│  logger.info("interview_started",                          │
│      user_id=user.id,                                      │
│      session_id=session.id,                                │
│      interview_type=session.type,                          │
│      correlation_id=correlation_id                         │
│  )                                                         │
└──────────────────────────┬─────────────────────────────────┘
                           │ Outputs
                           ▼
┌────────────────────────────────────────────────────────────┐
│                  JSON Log Format                           │
│                                                            │
│  {                                                         │
│    "event": "interview_started",                           │
│    "user_id": "uuid-here",                                 │
│    "session_id": "uuid-here",                              │
│    "interview_type": "technical",                          │
│    "correlation_id": "abc123",                             │
│    "timestamp": "2025-01-10T10:30:00Z",                    │
│    "level": "info"                                         │
│  }                                                         │
└────────────────────────────────────────────────────────────┘
                           │
                           ▼
                ┌──────────────────────┐
                │  Log Aggregation     │
                │  (ELK, CloudWatch,   │
                │   Datadog, etc.)     │
                └──────────────────────┘
```

## Testing Strategy

```
┌────────────────────────────────────────────────────────────┐
│                    Unit Tests                              │
│                  tests/unit/                               │
│  Test individual components in isolation                   │
│  Mock all dependencies                                     │
│  Fast, no external dependencies                            │
│                                                            │
│  - test_domain.py (entities, value objects)                │
│  - test_adapters.py (each adapter with mocked services)    │
│  - test_core.py (business logic with mocked ports)         │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│                Integration Tests                           │
│                tests/integration/                          │
│  Test component interactions                               │
│  Use test database, test Redis                             │
│  Slower, with external dependencies                        │
│                                                            │
│  - test_api.py (API endpoints with test DB)                │
│  - test_repositories.py (database operations)              │
│  - test_websocket.py (WebSocket communication)             │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│                 End-to-End Tests                           │
│                   tests/e2e/                               │
│  Test complete user workflows                              │
│  Full system, all components                               │
│  Slowest, complete integration                             │
│                                                            │
│  - test_interview_flow.py (complete interview lifecycle)   │
│  - test_voice_pipeline.py (VAD → STT → LLM → TTS)         │
└────────────────────────────────────────────────────────────┘
```

## Scalability Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Load Balancer                            │
└───────────────┬──────────────────┬──────────────────────────┘
                │                  │
    ┌───────────▼──────┐   ┌───────▼─────────┐
    │  API Server 1    │   │  API Server 2   │  Stateless
    │  (FastAPI)       │   │  (FastAPI)      │  Horizontally
    └───────────┬──────┘   └───────┬─────────┘  Scalable
                │                  │
                └──────────┬───────┘
                           │
            ┌──────────────┼───────────────┐
            │              │               │
    ┌───────▼──────┐ ┌─────▼────┐  ┌──────▼─────────┐
    │  PostgreSQL  │ │  Redis   │  │  External APIs │
    │  (Primary +  │ │ (Cluster)│  │  (Gemini, etc) │
    │   Replicas)  │ │          │  │                │
    └──────────────┘ └──────────┘  └────────────────┘

Scaling Strategy:
- API servers: Horizontal scaling (multiple instances)
- Database: Master-slave replication, read replicas
- Redis: Cluster mode for session state
- External APIs: Rate limiting, circuit breaker
- WebSocket: Sticky sessions or Redis pub/sub
- Voice processing: Separate microservices (STT, TTS, VAD)
```

## Key Architectural Benefits

### 1. **Testability**
- Domain logic is pure and easily testable
- Dependencies are mocked via interfaces
- Each layer can be tested in isolation

### 2. **Maintainability**
- Clear separation of concerns
- Changes to one layer don't affect others
- Easy to understand and navigate

### 3. **Flexibility**
- Swap implementations without changing business logic
- Add new providers by implementing ports
- Technology-agnostic core

### 4. **Scalability**
- Stateless API servers
- Horizontal scaling
- Independent service scaling
- Async I/O throughout

### 5. **Future-Proof**
- Provider independence (easy to switch LLMs)
- Framework independence (domain is pure Python)
- Database independence (repository pattern)
- Can migrate to microservices later

## Summary

This architecture provides:
- ✅ **Clean separation** between business logic and infrastructure
- ✅ **Provider independence** - switch LLM, STT, TTS without code changes
- ✅ **Testable** - mock all external dependencies
- ✅ **Scalable** - horizontal scaling, async I/O
- ✅ **Maintainable** - clear structure, easy to navigate
- ✅ **Production-ready** - error handling, logging, monitoring

The architecture is designed for **long-term success** with enterprise-grade quality and scalability from day one.

---

**Reference**: See `SDS.md` Section 4 for detailed folder structure and `EIP.md` for implementation phases.
