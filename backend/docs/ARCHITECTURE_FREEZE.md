# Architecture Freeze

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** FROZEN | **Date:** July 5, 2026  
**Frozen By:** Lead Architect | **Review Cycle:** Every 3 months or on major feature addition

---

## What "Frozen" Means

This document records the **final, approved architecture** for the AI Interview Platform backend as of Phase 0+1 completion. "Frozen" means:

1. **No structural changes** to folder layout, layer boundaries, or naming conventions without an ADR
2. **No new dependencies** added to the core/domain layers without architect review
3. **No LLM provider calls** outside the `ILLMProvider` abstraction without a breaking-change ADR
4. **No new database tables** without a corresponding Alembic migration reviewed by lead
5. **All deviations** must be documented as ADR amendments, not silent changes

This is NOT a freeze on features or business logic — it is a freeze on **structural and architectural decisions** that affect all teams.

---

## Frozen Folder Structure

```
backend/
├── app/
│   ├── main.py                         # FastAPI app factory — frozen entry point
│   ├── config.py                       # Pydantic Settings — frozen config contract
│   ├── dependencies.py                 # DI container — frozen dependency wiring
│   │
│   ├── domain/                         # ★ PURE PYTHON — no framework imports EVER
│   │   ├── entities/                   # Business objects (Session, Turn, User, Resume)
│   │   ├── value_objects/              # Immutable values (AudioChunk, Transcript, Score)
│   │   ├── interfaces/                 # Abstract contracts for all external services
│   │   │   ├── i_llm_provider.py       # ILLMProvider — ALL LLM calls go through here
│   │   │   ├── i_stt_service.py        # ISTTService
│   │   │   ├── i_tts_service.py        # ITTSService
│   │   │   ├── i_session_repository.py # ISessionRepository
│   │   │   └── i_user_repository.py    # IUserRepository
│   │   └── exceptions/                 # Domain-specific exceptions
│   │
│   ├── core/                           # Business logic — imports domain only
│   │   ├── interview/
│   │   │   ├── orchestrator.py         # InterviewOrchestrator — central coordinator
│   │   │   ├── decision_engine.py      # DecisionEngine — what question comes next
│   │   │   ├── prompt_builder.py       # PromptBuilder — constructs LLM prompts
│   │   │   └── context_enricher.py     # ContextEnricher — enriches session context
│   │   ├── evaluation/
│   │   │   ├── scoring_engine.py       # ScoringEngine — multi-dimensional scoring
│   │   │   └── feedback_engine.py      # FeedbackEngine — generates feedback
│   │   ├── parsing/
│   │   │   ├── resume_parser.py        # ResumeParser — extracts structured data
│   │   │   └── jd_parser.py            # JDParser — extracts job requirements
│   │   └── auth/
│   │       ├── auth_service.py         # AuthService — authentication logic
│   │       └── token_service.py        # TokenService — JWT management
│   │
│   ├── infrastructure/                 # Concrete implementations — imports core + domain
│   │   ├── llm/
│   │   │   ├── gemini_provider.py      # GeminiProvider implements ILLMProvider
│   │   │   ├── openai_provider.py      # OpenAIProvider implements ILLMProvider (future)
│   │   │   └── ollama_provider.py      # OllamaProvider implements ILLMProvider (future)
│   │   ├── stt/
│   │   │   └── faster_whisper_stt.py   # FasterWhisperSTT implements ISTTService
│   │   ├── tts/
│   │   │   └── edge_tts_service.py     # EdgeTTSService implements ITTSService
│   │   ├── db/
│   │   │   ├── models/                 # SQLAlchemy ORM models
│   │   │   ├── repositories/           # Concrete repository implementations
│   │   │   └── migrations/             # Alembic migration scripts
│   │   ├── cache/
│   │   │   └── redis_session_store.py  # Redis-backed session state
│   │   └── storage/
│   │       └── s3_storage.py           # S3 audio/resume/report storage
│   │
│   ├── api/
│   │   └── v1/
│   │       ├── routers/                # FastAPI route handlers
│   │       │   ├── auth.py
│   │       │   ├── sessions.py
│   │       │   ├── users.py
│   │       │   ├── resumes.py
│   │       │   └── health.py
│   │       ├── websocket/
│   │       │   └── interview_ws.py     # WebSocket handler
│   │       ├── schemas/                # Pydantic request/response models
│   │       └── middleware/             # API-layer middleware
│   │
│   └── shared/
│       ├── telemetry/
│       │   ├── tracing.py              # OpenTelemetry setup
│       │   ├── metrics.py              # Prometheus metrics
│       │   └── middleware.py           # Observability middleware
│       ├── events/
│       │   └── event_bus.py            # In-process event bus
│       └── utils/
│           └── audio_utils.py          # Audio format helpers
│
├── tests/
│   ├── unit/                           # Isolated unit tests (no I/O)
│   ├── integration/                    # Integration tests (DB, Redis, real services)
│   └── performance/                    # Budget-enforced performance tests
│
├── scripts/
│   ├── validate_architecture.py        # Automated layer dependency checker
│   ├── check_performance_budget.py     # Performance budget consistency checker
│   └── run_production_checks.sh        # Full pre-production gate script
│
├── docs/
│   ├── architecture/
│   │   ├── ADRs/                       # 12 Architecture Decision Records
│   │   └── DEPENDENCY_GRAPH.md
│   ├── performance/
│   │   └── PERFORMANCE_BUDGET.md
│   ├── observability/
│   │   └── OBSERVABILITY_ARCHITECTURE.md
│   ├── standards/
│   │   ├── API_STANDARDS.md
│   │   ├── WEBSOCKET_STANDARDS.md
│   │   ├── LOGGING_STANDARDS.md
│   │   ├── SECURITY_HARDENING.md
│   │   └── FEATURE_FLAGS.md
│   ├── deployment/
│   │   ├── CI_CD_READINESS.md
│   │   └── SCALABILITY_ARCHITECTURE.md
│   ├── ENGINEERING_READINESS_REPORT.md
│   ├── PRODUCTION_READINESS_CHECKLIST.md
│   └── ARCHITECTURE_FREEZE.md          # This file
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── alembic.ini
└── README.md
```

---

## Frozen Layer Dependency Rules

These rules are **enforced automatically** by `scripts/validate_architecture.py`.

```
┌────────────────────────────────────────────────────────────┐
│                    DEPENDENCY RULES                        │
│                                                            │
│  domain      →  (nothing — pure Python only)              │
│  core        →  domain                                     │
│  infrastructure → core + domain                            │
│  api         →  core + domain + shared                     │
│  shared      →  domain (never core or infrastructure)      │
│                                                            │
│  ✗ domain importing FastAPI        → BLOCKED               │
│  ✗ domain importing SQLAlchemy     → BLOCKED               │
│  ✗ domain importing Redis          → BLOCKED               │
│  ✗ core importing infrastructure   → BLOCKED               │
│  ✗ core importing FastAPI          → BLOCKED               │
│  ✗ core importing GeminiProvider   → BLOCKED               │
│  ✗ circular dependencies           → BLOCKED               │
└────────────────────────────────────────────────────────────┘
```

### Violation = Merge Block

Any PR introducing a layer violation will fail the CI pipeline at the "Architecture Validation" step and cannot be merged.

---

## Frozen Interfaces

The following interfaces are **frozen contracts**. Changing their method signatures requires:
1. A new ADR documenting why
2. All implementations updated simultaneously
3. All call sites updated
4. Version bump (if breaking)

### ILLMProvider

```python
# app/domain/interfaces/i_llm_provider.py

from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class LLMRequest:
    system_prompt: str
    user_message: str
    conversation_history: list[dict]
    max_tokens: int = 1024
    temperature: float = 0.7
    stream: bool = False

@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    input_tokens: int
    output_tokens: int
    latency_ms: float

class ILLMProvider(ABC):
    """Frozen interface. All LLM providers MUST implement this exactly."""

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @abstractmethod
    async def generate(self, request: LLMRequest) -> LLMResponse: ...

    @abstractmethod
    async def generate_stream(self, request: LLMRequest):
        """Async generator yielding str tokens."""
        ...

    @abstractmethod
    async def health_check(self) -> bool: ...
```

### ISTTService

```python
# app/domain/interfaces/i_stt_service.py

from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class STTRequest:
    audio_data: bytes
    sample_rate: int = 16000
    language: str = "en"
    word_timestamps: bool = False

@dataclass
class STTResponse:
    text: str
    confidence: float
    language: str
    duration_ms: float
    word_timestamps: list[dict] | None = None

class ISTTService(ABC):
    """Frozen interface. All STT services MUST implement this exactly."""

    @abstractmethod
    async def transcribe(self, request: STTRequest) -> STTResponse: ...

    @abstractmethod
    async def health_check(self) -> bool: ...
```

### ITTSService

```python
# app/domain/interfaces/i_tts_service.py

from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class TTSRequest:
    text: str
    voice: str = "en-US-AriaNeural"
    rate: str = "+0%"
    pitch: str = "+0Hz"
    output_format: str = "pcm"  # pcm | mp3 | wav

@dataclass
class TTSResponse:
    audio_data: bytes
    sample_rate: int
    duration_ms: float
    format: str

class ITTSService(ABC):
    """Frozen interface. All TTS services MUST implement this exactly."""

    @abstractmethod
    async def synthesize(self, request: TTSRequest) -> TTSResponse: ...

    @abstractmethod
    async def synthesize_stream(self, request: TTSRequest):
        """Async generator yielding bytes chunks."""
        ...

    @abstractmethod
    async def health_check(self) -> bool: ...
```

### ISessionRepository

```python
# app/domain/interfaces/i_session_repository.py

from abc import ABC, abstractmethod
from app.domain.entities.session import Session

class ISessionRepository(ABC):
    """Frozen interface. All session repositories MUST implement this exactly."""

    @abstractmethod
    async def create(self, session: Session) -> Session: ...

    @abstractmethod
    async def get_by_id(self, session_id: str) -> Session | None: ...

    @abstractmethod
    async def get_by_user_id(self, user_id: str, limit: int, offset: int) -> list[Session]: ...

    @abstractmethod
    async def update(self, session: Session) -> Session: ...

    @abstractmethod
    async def delete(self, session_id: str) -> bool: ...
```

---

## Frozen Core Entities

These entity shapes are frozen. Adding fields is allowed. Removing or renaming fields requires an ADR.

### Session

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Owner |
| `status` | Enum | `pending`, `in_progress`, `paused`, `completed`, `aborted` |
| `interview_type` | Enum | `technical`, `behavioral`, `hr` |
| `difficulty` | Enum | `easy`, `medium`, `hard` |
| `resume_id` | UUID? | Optional linked resume |
| `job_description` | str? | Optional job context |
| `turn_count` | int | Number of turns completed |
| `overall_score` | float? | Final score (0–10) |
| `started_at` | datetime? | When interview started |
| `ended_at` | datetime? | When interview ended |
| `created_at` | datetime | Row creation timestamp |
| `updated_at` | datetime | Row update timestamp |

### Turn

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `session_id` | UUID | Parent session |
| `turn_number` | int | Sequence within session |
| `turn_type` | Enum | `question`, `follow_up`, `clarification`, `closing` |
| `question_text` | str | AI question |
| `answer_text` | str? | User transcribed answer |
| `audio_duration_ms` | int? | User audio duration |
| `evaluation` | JSON? | Multi-dimensional evaluation |
| `score` | float? | Turn score (0–10) |
| `created_at` | datetime | Turn creation timestamp |

### User

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `email` | str | Unique email |
| `name` | str | Display name |
| `password_hash` | str | Argon2id hash |
| `role` | Enum | `user`, `premium`, `admin` |
| `is_active` | bool | Account active |
| `created_at` | datetime | Registration timestamp |
| `updated_at` | datetime | Last update timestamp |

---

## Frozen API Contract

### Base URL

```
/v1/{resource}
```

**Frozen. Changing to `/v2` requires deprecating `/v1` with 6-month notice.**

### Frozen Endpoint List (Phase 2–20)

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/v1/auth/register` | Register user |
| `POST` | `/v1/auth/login` | Login |
| `POST` | `/v1/auth/refresh` | Refresh token |
| `POST` | `/v1/auth/logout` | Logout |
| `GET` | `/v1/users/me` | Get current user |
| `PATCH` | `/v1/users/me` | Update current user |
| `DELETE` | `/v1/users/me` | Delete account |
| `GET` | `/v1/users/me/export` | GDPR data export |
| `POST` | `/v1/resumes` | Upload resume |
| `GET` | `/v1/resumes` | List resumes |
| `GET` | `/v1/resumes/{id}` | Get resume |
| `DELETE` | `/v1/resumes/{id}` | Delete resume |
| `POST` | `/v1/sessions` | Create session |
| `GET` | `/v1/sessions` | List sessions |
| `GET` | `/v1/sessions/{id}` | Get session |
| `DELETE` | `/v1/sessions/{id}` | Delete session |
| `POST` | `/v1/sessions/{id}/start` | Start interview |
| `POST` | `/v1/sessions/{id}/pause` | Pause interview |
| `POST` | `/v1/sessions/{id}/resume` | Resume interview |
| `POST` | `/v1/sessions/{id}/end` | End interview |
| `GET` | `/v1/sessions/{id}/report` | Get session report |
| `GET` | `/v1/sessions/{id}/turns` | List turns |
| `WS` | `/v1/ws/session/{id}` | Interview WebSocket |
| `GET` | `/v1/health` | Public health |
| `GET` | `/v1/health/liveness` | Liveness probe |
| `GET` | `/v1/health/readiness` | Readiness probe |
| `GET` | `/v1/health/detailed` | Detailed health (auth) |
| `GET` | `/metrics` | Prometheus metrics |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/redoc` | ReDoc UI |
| `GET` | `/openapi.json` | OpenAPI spec |

---

## Frozen WebSocket Event Names

Event names are **string constants** — changing them breaks all connected clients.

```python
# app/shared/events/ws_events.py — FROZEN

class WSClientEvent:
    AUDIO_CHUNK = "audio_chunk"           # binary frame
    VAD_SPEECH_START = "vad_speech_start"
    VAD_SPEECH_END = "vad_speech_end"
    PAUSE_SESSION = "pause_session"
    RESUME_SESSION = "resume_session"
    END_SESSION = "end_session"
    PING = "ping"

class WSServerEvent:
    CONNECTION_ESTABLISHED = "connection_established"
    SESSION_STARTED = "session_started"
    AI_TURN_START = "ai_turn_start"
    AUDIO_CHUNK = "audio_chunk"           # binary frame
    AI_TURN_END = "ai_turn_end"
    VAD_SPEECH_DETECTED = "vad_speech_detected"
    VAD_SILENCE_DETECTED = "vad_silence_detected"
    TRANSCRIPTION_PARTIAL = "transcription_partial"
    TRANSCRIPTION_FINAL = "transcription_final"
    USER_TURN_PROCESSING = "user_turn_processing"
    EVALUATION_PREVIEW = "evaluation_preview"
    SESSION_PAUSED = "session_paused"
    SESSION_RESUMED = "session_resumed"
    SESSION_END = "session_end"
    ERROR = "error"
    PONG = "pong"
```

---

## Frozen Database Schema Version

**Current schema version:** `001_initial` (Alembic revision)

All schema changes require a new Alembic migration. The migration file naming convention is frozen:

```
{revision_id}_{short_description}.py
```

Example: `001_initial_schema.py`, `002_add_resume_table.py`

---

## Frozen Technology Stack

| Component | Technology | Version | Frozen Since |
|-----------|-----------|---------|--------------|
| Language | Python | 3.11.x | Phase 0 |
| Web Framework | FastAPI | 0.104.x | Phase 0 |
| ASGI Server | Uvicorn | 0.24.x | Phase 0 |
| Database | PostgreSQL | 15.x | Phase 0 |
| ORM | SQLAlchemy | 2.0.x | Phase 0 |
| Migrations | Alembic | 1.12.x | Phase 0 |
| Cache | Redis | 7.x | Phase 0 |
| STT | Faster-Whisper | 0.10.x | Phase 0 |
| TTS | Edge-TTS | 6.x | Phase 0 |
| LLM (primary) | Gemini 1.5 Pro | API | Phase 0 |
| Auth | JWT RS256 (python-jose) | 3.x | Phase 0 |
| Config | Pydantic Settings | 2.x | Phase 0 |
| Logging | Structlog | 23.x | Phase 0 |
| Metrics | Prometheus Client | 0.18.x | Phase 0 |
| Tracing | OpenTelemetry | 1.x | Phase 0 |

**Upgrading a frozen technology** requires:
1. Risk assessment (breaking changes?)
2. Testing in dev + staging
3. Updated ADR if behaviour changes
4. Incremental version bump (patch → minor → major)

---

## Change Management Process

### Allowed Without ADR

- Adding new endpoint (new route, new schema)
- Adding new field to an entity (additive)
- Adding a new ADR
- Adding a new test
- Fixing a bug within an existing layer
- Adding new feature flag
- Updating documentation

### Requires ADR

- Changing an interface method signature
- Adding a new infrastructure dependency to `core` or `domain`
- Changing the folder structure
- Replacing a technology in the stack
- Removing an entity field
- Adding a new database table
- Changing authentication mechanism
- Changing the WebSocket protocol version

### Requires Architect Sign-Off + ADR

- Breaking the layer dependency rules
- Replacing the LLM abstraction pattern
- Splitting a service into microservices
- Changing the deployment architecture

---

## Architecture Review Cadence

| Review | Frequency | Participants |
|--------|-----------|--------------|
| **Weekly architecture sync** | Weekly | Lead Architect + Tech Leads |
| **ADR review** | On each new ADR | Lead Architect |
| **Freeze document review** | Every 3 months | Full engineering team |
| **Major version bump** | As needed | Lead Architect + CTO |

---

## Freeze History

| Version | Date | Changes | Author |
|---------|------|---------|--------|
| **1.0.0** | July 5, 2026 | Initial architecture freeze (Phase 0+1 complete) | Lead Architect |

---

*The architecture freeze is a stability contract, not a creativity barrier. Use the ADR process to evolve the architecture deliberately and collaboratively.*
