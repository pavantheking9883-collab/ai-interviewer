# Engineering Implementation Plan (EIP)
# AI Interview Preparation Platform

**Version:** 1.0.0  
**Status:** Active  
**Date:** July 5, 2026  
**Based on:** SDS v1.1.0  
**Author:** Engineering Team

---

## Document Purpose

This Engineering Implementation Plan (EIP) converts the Software Design Specification (SDS) into a concrete, phase-by-phase implementation roadmap. Every phase defines exact files to create, interfaces to implement, classes to build, services, repositories, DTOs, models, API endpoints, WebSocket events, and test coverage requirements.

This document is the single source of truth for build order, dependency management, and sprint planning.

---

## Implementation Principles

1. **Dependency-first ordering** — Infrastructure before application logic; ports before adapters; adapters before engines
2. **Test at the boundary** — Every port interface gets a contract test; every adapter gets an integration test
3. **No orphan modules** — Nothing is built without a consuming caller being built in the same or next phase
4. **Clean Architecture enforced** — No upward imports: infrastructure never imports core; adapters never import domain directly through anything but ports
5. **Feature flags from day one** — Every non-critical feature is behind a config flag so incomplete features never block deployment
6. **Vertical slice readiness** — By the end of each phase the system must be runnable and testable end-to-end for what has been built

---

## Phase Map

```
Phase 0  Development Environment
Phase 1  Project Scaffold
Phase 2  Authentication
Phase 3  Database & Repositories
Phase 4  WebSocket Infrastructure
Phase 5  Voice Streaming
Phase 6  Voice Activity Detection (VAD)
Phase 7  Speech-to-Text (Faster-Whisper)
Phase 8  Conversation Memory
Phase 9  LLM Provider Abstraction
Phase 10 Prompt Builder
Phase 11 Interview Orchestrator
Phase 12 Decision Engine (Modular)
Phase 13 Evaluation Engine
Phase 14 Emotion & Behavioral Analysis Engine
Phase 15 Context Enrichment Layer
Phase 16 Text-to-Speech (Edge TTS)
Phase 17 Frontend Integration
Phase 18 Interview Analytics Engine
Phase 19 Feedback Engine & Reports
Phase 20 Deployment & Production Hardening
```

---

## Phase 0 — Development Environment

### Objective
Establish a fully reproducible local development environment. Every engineer clones the repo and runs one command to get a working system.

### Deliverables
- Docker Compose stack (PostgreSQL, Redis, MinIO)
- Python virtual environment configuration
- Flutter SDK setup
- Pre-commit hooks (linting, formatting, secret scanning)
- Environment variable template
- Developer onboarding README

### Files to Create

```
.devcontainer/
  devcontainer.json           # VS Code dev container config
  Dockerfile                  # Dev container image

backend/
  pyproject.toml              # Project metadata, dependencies, tool config
  .python-version             # Pin Python 3.12
  .env.example                # All required env vars with placeholder values
  docker-compose.yml          # postgres, redis, minio services
  docker-compose.override.yml # Dev overrides (volumes, ports)
  Makefile                    # make dev, make test, make lint, make migrate
  .pre-commit-config.yaml     # ruff, mypy, bandit, detect-secrets

frontend/
  pubspec.yaml                # Flutter dependencies pinned
  analysis_options.yaml       # Dart linter rules
  .env.example                # API_URL, WS_URL

.github/
  workflows/
    ci.yml                    # Lint + test on every PR
    security.yml              # bandit + trivy on every push
```

### Dependencies
- Docker Desktop installed
- Python 3.12
- Flutter 3.x SDK
- Git

### Key Tool Versions (pin all)

| Tool | Version |
|---|---|
| Python | 3.12.x |
| FastAPI | 0.115.x |
| SQLAlchemy | 2.0.x |
| Alembic | 1.13.x |
| Pydantic | 2.7.x |
| asyncpg | 0.29.x |
| Redis (py) | 5.0.x |
| structlog | 24.x |
| pytest | 8.x |
| Flutter | 3.22.x |
| Dart | 3.4.x |

### Testing Strategy
- Verify `docker compose up` starts all services clean
- Verify `make test` runs the (empty) test suite without error
- Verify pre-commit hooks fire on a test commit

### Acceptance Criteria
- [ ] `docker compose up -d` starts postgres, redis, minio with no errors
- [ ] `pytest` runs successfully (0 tests, 0 failures)
- [ ] `flutter doctor` reports no critical issues
- [ ] `.env.example` contains every variable referenced anywhere in codebase
- [ ] Pre-commit hooks block commits with detected secrets

### Estimated Complexity: LOW (1–2 days)

---

## Phase 1 — Project Scaffold

### Objective
Create the complete folder structure, empty module stubs, and base classes that define the architecture skeleton. Every module referenced in the SDS exists as at least an importable stub.

### Deliverables
- Complete backend directory tree (all `__init__.py` files)
- All port interface stubs (ABC classes, method signatures only)
- Domain entity stubs
- Value object enums
- Base exception hierarchy
- FastAPI app factory (no routes yet)
- Logging configuration
- Settings class

### Files to Create

**Backend Core Scaffold:**
```
backend/app/
  __init__.py
  main.py                     # FastAPI app factory, lifespan hooks
  config.py                   # Settings (pydantic-settings, all env vars)
  dependencies.py             # FastAPI DI stubs

  domain/
    entities/
      __init__.py
      user.py                 # User entity (dataclass, no ORM)
      resume.py
      interview_session.py
      question.py
      answer.py
      score.py
      evaluation_record.py    # NEW v1.1
      emotion_snapshot.py     # NEW v1.1
      feedback.py
      report.py
      session_analytics.py    # NEW v1.1
    value_objects/
      __init__.py
      interview_type.py       # Enum: HR | TECHNICAL | BEHAVIORAL | MIXED
      difficulty_level.py     # Enum: EASY | MEDIUM | HARD | ADAPTIVE
      session_status.py       # Enum: PENDING|ACTIVE|PAUSED|COMPLETING|COMPLETED|FAILED|ABANDONED
      question_type.py        # Enum: OPENING|TECHNICAL|BEHAVIORAL|FOLLOWUP|CLOSING
      emotion_signal.py       # Enum: CONFIDENT|NERVOUS|EXCITED|CONFUSED|FRUSTRATED|NEUTRAL
      fast_path_command.py    # Enum: REPEAT|PAUSE|RESUME|NEXT|VOLUME_UP|VOLUME_DOWN|HELP|REPLAY

  ports/
    __init__.py
    llm_provider.py           # ABC: generate, stream_generate, embed, function_call
    stt_provider.py           # ABC: transcribe, stream_transcribe
    vad_provider.py           # ABC: detect_speech, stream_vad
    tts_provider.py           # ABC: synthesize, stream_synthesize
    storage_provider.py       # ABC: save, load, delete, get_presigned_url
    cache_provider.py         # ABC: get, set, delete, invalidate_prefix
    event_bus.py              # ABC: publish, subscribe, unsubscribe

  shared/
    exceptions.py             # Full exception hierarchy
    events.py                 # Domain event dataclasses
    logging/
      logger.py               # structlog configuration
      formatters.py
    utils/
      audio.py                # Audio format helpers (stubs)
      text.py                 # Text cleaning helpers (stubs)
      datetime_utils.py
```

### Interfaces to Define

**`ports/llm_provider.py`**
```
LLMConfig:
  temperature: float
  max_tokens: int
  json_mode: bool
  tools: Optional[List[ToolDefinition]]
  stream: bool

LLMResponse:
  content: str
  usage: TokenUsage
  tool_calls: Optional[List[ToolCall]]

class LLMProvider(ABC):
  generate(prompt, config) -> LLMResponse
  stream_generate(prompt, config) -> AsyncIterator[str]
  embed(text) -> List[float]
  function_call(prompt, tools, config) -> ToolCall
  structured_generate(prompt, schema, config) -> dict
```

**`ports/vad_provider.py`**
```
VADResult:
  is_speech: bool
  confidence: float
  frame_seq: int

class VADProvider(ABC):
  detect_speech(audio_frame: bytes) -> VADResult
  stream_vad(audio_stream) -> AsyncIterator[VADResult]
  set_sensitivity(level: int) -> None   # 0=aggressive, 3=lenient
```

**`ports/event_bus.py`**
```
class EventBus(ABC):
  publish(channel: str, event: DomainEvent) -> None
  subscribe(channel: str, handler: Callable) -> str  # returns subscription_id
  unsubscribe(subscription_id: str) -> None
```

### Domain Events (`shared/events.py`)
```
@dataclass
class DomainEvent:
  event_id: UUID
  session_id: UUID
  timestamp: datetime
  event_type: str

SessionStarted(DomainEvent)
AnswerReceived(DomainEvent): transcript, turn_no
QuestionGenerated(DomainEvent): question_text, question_type, turn_no
ScoreUpdated(DomainEvent): turn_no, score
EvaluationUpdated(DomainEvent): turn_no, evaluation
EmotionUpdated(DomainEvent): turn_no, dominant_signal, signals
TurnCompleted(DomainEvent): turn_no
InterviewCompleted(DomainEvent): total_turns
FeedbackGenerated(DomainEvent): report_id
AnalyticsCalculated(DomainEvent): session_id
FastPathCommandDetected(DomainEvent): command
```

### Settings Class (`config.py`)
```
class Settings(BaseSettings):
  # Database
  DATABASE_URL: str
  REDIS_URL: str

  # LLM
  LLM_PROVIDER: str = "gemini"
  GEMINI_API_KEY: SecretStr
  GEMINI_MODEL: str = "gemini-2.0-flash"
  OLLAMA_BASE_URL: str = "http://localhost:11434"
  OLLAMA_MODEL: str = "qwen2.5:14b"

  # STT
  STT_PROVIDER: str = "faster_whisper"
  WHISPER_MODEL_SIZE: str = "medium"
  WHISPER_DEVICE: str = "cpu"

  # VAD
  VAD_PROVIDER: str = "silero"
  VAD_SENSITIVITY: int = 2

  # TTS
  TTS_PROVIDER: str = "edge_tts"
  EDGE_TTS_DEFAULT_VOICE: str = "en-US-AriaNeural"

  # Storage
  STORAGE_PROVIDER: str = "local"
  S3_BUCKET: Optional[str]
  S3_REGION: Optional[str]

  # Auth
  SECRET_KEY_PRIVATE: SecretStr
  SECRET_KEY_PUBLIC: str
  ACCESS_TOKEN_TTL_MINUTES: int = 15
  REFRESH_TOKEN_TTL_DAYS: int = 30
  WS_TOKEN_TTL_MINUTES: int = 5

  # Operations
  MAX_CONCURRENT_SESSIONS: int = 500
  ENABLE_AUDIO_RECORDING: bool = False
  LOG_LEVEL: str = "INFO"
  SENTRY_DSN: Optional[str]

  # Feature flags
  ENABLE_EMOTION_ENGINE: bool = True
  ENABLE_FAST_PATH: bool = True
  ENABLE_ANALYTICS_ENGINE: bool = True
  ENABLE_COLLABORATION_ENGINE: bool = False
```

### Testing Strategy
- Verify all modules are importable (`python -c "import app"`)
- Verify Settings loads without errors from `.env.example`
- Verify all ABC classes raise `NotImplementedError` when instantiated directly

### Acceptance Criteria
- [ ] `from app.ports.llm_provider import LLMProvider` succeeds
- [ ] All value object enums contain all expected members
- [ ] All domain events are importable and instantiable
- [ ] Settings class parses `.env.example` without validation errors
- [ ] `pytest tests/unit/test_scaffold.py` passes (import smoke tests)

### Estimated Complexity: LOW (1–2 days)

---

## Phase 2 — Authentication

### Objective
Implement complete user identity management: registration, login, JWT issuance (access + refresh + WS tokens), token rotation, revocation, email verification, and password reset. This unblocks every subsequent phase that requires a `current_user`.

### Deliverables
- User registration and login endpoints
- JWT RS256 access token + opaque refresh token flow
- Token blacklist via Redis
- Email verification stub (sendable when SMTP configured)
- Password reset flow
- FastAPI `get_current_user` dependency
- Auth middleware

### Files to Create

```
backend/app/
  infrastructure/
    database/
      base.py                 # SQLAlchemy declarative base, metadata
      session.py              # async_sessionmaker, get_db dependency
      models/
        user.py               # User ORM model

  repositories/
    user_repository.py        # CRUD for User; ownership checks

  api/v1/
    routers/
      auth.py                 # All auth endpoints
      users.py                # /users/me endpoints

  core/
    auth/
      jwt_service.py          # RS256 token creation, validation, WS token
      password_service.py     # bcrypt hash/verify
      token_blacklist.py      # Redis-backed jti blacklist

  shared/
    middleware/
      auth_middleware.py      # Bearer token extraction + validation
      rate_limit_middleware.py # Per-IP sliding window

tests/
  unit/
    test_jwt_service.py
    test_password_service.py
  integration/
    test_auth_endpoints.py
```

### Classes

**`core/auth/jwt_service.py`**
```
class JWTService:
  create_access_token(user_id, email) -> str
  create_refresh_token() -> tuple[str, str]  # raw, hashed
  create_ws_token(user_id, session_id) -> str
  decode_token(token) -> TokenPayload
  is_token_revoked(jti) -> bool
  revoke_token(jti, ttl) -> None
```

**`core/auth/token_blacklist.py`**
```
class TokenBlacklist:
  add(jti: str, ttl_seconds: int) -> None
  is_blacklisted(jti: str) -> bool
```

**`repositories/user_repository.py`**
```
class UserRepository:
  create(email, hashed_password, full_name) -> User
  get_by_email(email) -> Optional[User]
  get_by_id(user_id) -> Optional[User]
  update(user_id, **fields) -> User
  set_verified(user_id) -> None
  update_password(user_id, hashed_password) -> None
  delete(user_id) -> None
```

### DTOs

```
# Request
RegisterRequest:   email, password, full_name
LoginRequest:      email, password
RefreshRequest:    refresh_token
ResetPasswordRequest: token, new_password
ChangePasswordRequest: current_password, new_password

# Response
AuthResponse:      access_token, refresh_token, token_type, expires_in
UserResponse:      id, email, full_name, avatar_url, is_verified, created_at
WSTokenResponse:   ws_token, expires_in
```

### Database Changes
```sql
-- Runs via Alembic migration 0001_create_users.py
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    avatar_url      TEXT,
    is_active       BOOLEAN DEFAULT TRUE,
    is_verified     BOOLEAN DEFAULT FALSE,
    verification_token VARCHAR(255),
    reset_token     VARCHAR(255),
    reset_token_expires_at TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Refresh tokens table
CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(255) NOT NULL,
    jti         VARCHAR(255) NOT NULL,
    expires_at  TIMESTAMPTZ NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);
```

### API Endpoints

| Method | Path | Handler | Auth |
|---|---|---|---|
| POST | `/api/v1/auth/register` | `register` | Public |
| POST | `/api/v1/auth/login` | `login` | Public |
| POST | `/api/v1/auth/refresh` | `refresh_token` | Refresh token |
| POST | `/api/v1/auth/logout` | `logout` | Bearer |
| POST | `/api/v1/auth/forgot-password` | `forgot_password` | Public |
| POST | `/api/v1/auth/reset-password` | `reset_password` | Reset token |
| GET  | `/api/v1/auth/verify-email/{token}` | `verify_email` | Public |
| GET  | `/api/v1/users/me` | `get_me` | Bearer |
| PUT  | `/api/v1/users/me` | `update_me` | Bearer |
| PUT  | `/api/v1/users/me/password` | `change_password` | Bearer |
| DELETE | `/api/v1/users/me` | `delete_me` | Bearer |

### Testing Strategy
- Unit: JWT encode/decode round-trip, bcrypt hash/verify, blacklist add/check
- Integration: Full register→login→refresh→logout flow
- Integration: Token expiry, revocation, and blacklist behavior
- Integration: Rate limiting triggers on repeated failed logins

### Acceptance Criteria
- [ ] Register → login → receive valid JWT pair
- [ ] Access token decodes to correct user_id and email
- [ ] Refresh rotates both tokens and blacklists old refresh jti
- [ ] Accessing `/users/me` with expired token returns 401
- [ ] 6 consecutive failed logins returns 429
- [ ] WS token issued, bound to session_id, validates correctly

### Risks
- Key management: RS256 private key must be stored securely; rotate procedure documented
- Token clock skew between services

### Estimated Complexity: MEDIUM (3–4 days)

---

## Phase 3 — Database & Repositories

### Objective
Implement all ORM models, Alembic migrations, and repository classes for the full data model. This phase creates the persistence layer that all subsequent phases write to and read from.

### Deliverables
- All SQLAlchemy ORM models
- All Alembic migrations (in correct dependency order)
- All repository classes with full CRUD + domain-specific queries
- Async database session management
- Integration tests for all repositories

### Files to Create

```
backend/app/
  infrastructure/
    database/
      base.py                 # declarative_base(), metadata
      session.py              # async engine, sessionmaker, get_db
      models/
        user.py               # (Phase 2 already created)
        resume.py
        job_description.py
        interview_session.py
        question.py
        answer.py
        score.py
        evaluation_record.py
        emotion_snapshot.py
        report.py
        feedback_item.py
        session_analytics.py
        collaboration_note.py
        question_library.py
    repositories/
      base_repository.py      # Generic async CRUD base
      user_repository.py      # (Phase 2)
      resume_repository.py
      job_description_repository.py
      interview_repository.py
      question_repository.py
      answer_repository.py
      score_repository.py
      evaluation_repository.py
      emotion_repository.py
      report_repository.py
      analytics_repository.py
      question_library_repository.py

alembic/
  env.py
  versions/
    0001_create_users.py          # Phase 2
    0002_create_resumes.py
    0003_create_job_descriptions.py
    0004_create_interview_sessions.py
    0005_create_questions_answers.py
    0006_create_scores.py
    0007_create_evaluation_records.py
    0008_create_emotion_snapshots.py
    0009_create_reports_feedback.py
    0010_create_session_analytics.py
    0011_create_collaboration_notes.py
    0012_create_question_library.py
    0013_seed_question_library.py

scripts/
  seed_questions.py           # Populate question_library with 200+ questions

tests/
  integration/
    test_resume_repository.py
    test_interview_repository.py
    test_question_repository.py
    test_score_repository.py
    test_evaluation_repository.py
```

### Repository Interfaces

**`base_repository.py`**
```
class BaseRepository[T]:
  get_by_id(id: UUID) -> Optional[T]
  list(filters: dict, limit: int, offset: int) -> List[T]
  create(**kwargs) -> T
  update(id: UUID, **kwargs) -> T
  delete(id: UUID) -> bool
  exists(id: UUID) -> bool
```

**`interview_repository.py`**
```
class InterviewRepository(BaseRepository[InterviewSession]):
  get_user_sessions(user_id, status, limit, offset) -> List[InterviewSession]
  update_status(session_id, status) -> None
  set_started(session_id) -> None
  set_ended(session_id) -> None
  get_with_full_context(session_id) -> InterviewSessionFull
    # loads: resume, jd, questions, answers, scores, evaluations
```

**`question_repository.py`**
```
class QuestionRepository(BaseRepository[Question]):
  get_session_questions(session_id) -> List[Question]
  get_next_from_library(interview_type, topic, difficulty, exclude_ids) -> Question
  get_by_sequence(session_id, seq_no) -> Optional[Question]
```

**`score_repository.py`**
```
class ScoreRepository(BaseRepository[Score]):
  get_session_scores(session_id) -> List[Score]
  get_aggregate(session_id) -> SessionAggregate
  get_latest_for_session(session_id) -> Optional[Score]
```

### Testing Strategy
- Integration tests using `testcontainers` (real PostgreSQL, no mocks)
- Each repository tested: create, read, update, delete, ownership checks
- Migration forward/backward tested
- Seed data verified (question counts per type/difficulty)

### Acceptance Criteria
- [ ] All migrations run forward without error on clean DB
- [ ] All migrations run backward (downgrade) without error
- [ ] Each repository CRUD test passes
- [ ] User cannot read another user's interview sessions (ownership check)
- [ ] `seed_questions.py` populates ≥ 200 questions across all types/difficulties
- [ ] DB indexes created (verified via `\d` inspection)

### Risks
- Migration order mistakes break foreign key constraints — test on clean DB before merging
- Async SQLAlchemy session management edge cases with concurrent requests

### Estimated Complexity: MEDIUM (3–4 days)

---

## Phase 4 — WebSocket Infrastructure

### Objective
Build the WebSocket connection manager, session registry, event envelope system, ping/pong keepalive, reconnect handling, and the Redis Pub/Sub event bus adapter. This is the communication backbone all real-time features depend on.

### Deliverables
- WebSocket connection manager (session registry)
- Event Bus port + Redis adapter
- Interview WS endpoint (skeleton — accepts connections, validates WS JWT)
- Audio WS endpoint (skeleton — accepts binary frames)
- Ping/pong keepalive
- Grace-period reconnect logic
- In-memory event bus adapter (for testing)

### Files to Create

```
backend/app/
  api/ws/
    interview_ws.py           # WS endpoint: /ws/interview/{session_id}
    audio_ws.py               # WS endpoint: /ws/audio/{session_id}
    connection_manager.py     # SessionRegistry: add, remove, send_to_session
    ws_auth.py                # WS JWT validation middleware

  adapters/
    events/
      redis_event_bus_adapter.py
      inmemory_event_bus_adapter.py
      event_bus_factory.py

  core/
    ws/
      event_envelope.py       # Outbound event serializer
      event_router.py         # Inbound event dispatcher (event_name -> handler)
      keepalive.py            # Ping/pong manager per session
      reconnect_manager.py    # Grace timer, state restoration on reconnect

tests/
  unit/
    test_event_envelope.py
    test_event_router.py
  integration/
    test_ws_connection.py     # Connect, authenticate, ping/pong
    test_event_bus.py         # Publish/subscribe round-trip
```

### Classes

**`connection_manager.py`**
```
class ConnectionManager:
  connect(session_id, websocket) -> None
  disconnect(session_id) -> None
  send_event(session_id, event_name, payload) -> None
  send_binary(session_id, data: bytes) -> None
  is_connected(session_id) -> bool
  get_active_sessions() -> List[str]
```

**`event_envelope.py`**
```
class EventEnvelope:
  build(event: str, session_id: str, payload: dict) -> dict
  serialize(envelope: dict) -> str      # JSON
  parse(raw: str) -> EventEnvelope      # validates schema

OUTBOUND_EVENTS = {
  "session_started", "transcript_partial", "transcript_final",
  "thinking", "audio_chunk", "audio_end", "question_text",
  "turn_end", "session_paused", "session_resumed",
  "interview_ending", "report_ready", "error", "pong",
  "speech_start", "speech_end",           # VAD events (Phase 6)
  "emotion_update",                       # Emotion events (Phase 14)
  "fast_path_ack"                         # Fast Path (Phase 15)
}
```

**`reconnect_manager.py`**
```
class ReconnectManager:
  start_grace_timer(session_id, ttl_seconds=60) -> None
  cancel_grace_timer(session_id) -> None
  is_in_grace_period(session_id) -> bool
  mark_abandoned(session_id) -> None
```

### WebSocket Events (this phase implements)

| Event | Direction | Implemented |
|---|---|---|
| `ping` | C→S | Yes |
| `pong` | S→C | Yes |
| `session_ready` | C→S | Received, queued for Phase 11 |
| `end_session` | C→S | Received, basic handler |
| `pause_session` | C→S | Received, basic handler |
| `resume_session` | C→S | Received, basic handler |
| `error` | S→C | Yes (error envelope) |

### API Endpoints Added
```
POST /api/v1/interviews/{id}/ws-token   # Issue 5-min WS JWT
```

### Testing Strategy
- Unit: EventEnvelope build/serialize/parse, unknown events rejected
- Unit: EventRouter dispatches to correct handler
- Integration: WS connect with valid JWT succeeds
- Integration: WS connect with invalid JWT returns 403 before upgrade
- Integration: Ping → pong within 500ms
- Integration: Disconnect → grace timer starts → reconnect restores session
- Integration: Event Bus publish → subscriber receives within 100ms

### Acceptance Criteria
- [ ] WS connection accepted only with valid WS JWT
- [ ] Invalid JWT rejects upgrade with 403
- [ ] Ping/pong round-trip < 500ms under local load
- [ ] Disconnect → reconnect within 60s → session state restored from Redis
- [ ] Disconnect → no reconnect within 60s → session marked ABANDONED
- [ ] Event bus publish/subscribe works across two separate worker processes

### Risks
- Redis Pub/Sub message ordering not guaranteed — events must carry sequence numbers
- Binary frame handling edge case: partial frame delivery on slow connections

### Estimated Complexity: HIGH (4–5 days)

---

---

## Phase 5 — Voice Streaming

### Objective
Build the audio ingestion pipeline: binary frame receiver, frame validation, buffering, and the audio channel WebSocket handler. This phase delivers the raw audio transport layer that VAD and STT consume in the next two phases.

### Deliverables
- Audio WebSocket handler (`/ws/audio/{session_id}`)
- Binary frame parser (header + PCM payload)
- Audio buffer per session (Redis Stream)
- Frame sequence validator (out-of-order detection)
- Audio format utilities (PCM16 → WAV conversion for STT)
- Client-side audio capture (Flutter `record` package integration)

### Files to Create

```
backend/app/
  api/ws/
    audio_ws.py               # Binary WS endpoint, frame ingestion loop
  core/
    audio/
      frame_parser.py         # Parse 8-byte header + PCM payload
      audio_buffer.py         # Per-session Redis Stream buffer
      sequence_validator.py   # Detect gaps, duplicates, reorder within window
      format_converter.py     # PCM16 -> WAV, OGG -> PCM16

frontend/lib/
  features/interview/
    data/datasources/
      audio_capture_service.dart   # Mic capture, chunk splitting, WS send
    presentation/widgets/
      voice_waveform_widget.dart   # Amplitude visualization
```

### Classes

**`frame_parser.py`**
```
@dataclass
class AudioFrame:
  seq_no:    int        # 4-byte big-endian from header
  flags:     int        # 4-byte: bit 0 = is_last_frame
  payload:   bytes      # PCM16 mono 16kHz, 2560 bytes (160ms)
  session_id: str
  received_at: float    # monotonic timestamp

class AudioFrameParser:
  parse(raw_bytes: bytes, session_id: str) -> AudioFrame
  validate_size(frame: AudioFrame) -> bool   # max 64KB
  is_last(frame: AudioFrame) -> bool
```

**`audio_buffer.py`**
```
class AudioBuffer:
  push(session_id: str, frame: AudioFrame) -> None
    # XADD to Redis Stream: audio:{session_id}
  drain(session_id: str, count: int) -> List[AudioFrame]
    # XREAD from Redis Stream
  flush(session_id: str) -> List[AudioFrame]
    # Read all remaining frames for final transcription
  clear(session_id: str) -> None
```

**`sequence_validator.py`**
```
class SequenceValidator:
  validate(session_id: str, frame: AudioFrame) -> ValidationResult
    # Returns: OK | DUPLICATE | GAP | OUT_OF_ORDER
  get_expected_seq(session_id: str) -> int
  reset(session_id: str) -> None
```

**`format_converter.py`**
```
class AudioFormatConverter:
  pcm16_to_wav(pcm_data: bytes, sample_rate=16000, channels=1) -> bytes
  wav_to_pcm16(wav_data: bytes) -> bytes
  calculate_rms(pcm_data: bytes) -> float   # for waveform visualization
  get_duration_ms(pcm_data: bytes, sample_rate=16000) -> float
```

### Flutter: `audio_capture_service.dart`
```
class AudioCaptureService:
  startCapture(sessionId: String) -> Stream<Uint8List>
    # record package: 16kHz, mono, PCM16
    # split into 160ms chunks (2560 bytes)
    # prepend 8-byte header (seq_no + flags)
    # send via WebSocket binary channel
  stopCapture() -> void
  pauseCapture() -> void
  resumeCapture() -> void
  get amplitudeStream -> Stream<double>   # for waveform widget
```

### WebSocket Events Added

| Event | Direction | Payload |
|---|---|---|
| `audio_chunk` | C→S | Binary frame (header + PCM16) |
| `audio_end` | C→S | `{ seq_total: int }` |

### Audio Pipeline Configuration
```
Sample rate:    16,000 Hz
Channels:       1 (mono)
Bit depth:      16-bit signed PCM
Chunk size:     160ms = 2,560 bytes
Max frame size: 64KB
Redis Stream:   audio:{session_id}  (TTL: 10 min)
```

### Testing Strategy
- Unit: `AudioFrameParser` — valid frame, oversized frame, corrupt header
- Unit: `SequenceValidator` — in-order, gap, duplicate, reorder
- Unit: `AudioFormatConverter` — PCM→WAV→PCM round-trip, RMS calculation
- Integration: Binary WS frames reach Redis Stream intact
- Integration: Frame sequence gap triggers error event to client
- Flutter: `AudioCaptureService` emits correctly sized chunks at correct rate

### Acceptance Criteria
- [ ] 160ms PCM16 chunks arrive at server and land in Redis Stream within 50ms
- [ ] Oversized frames (> 64KB) rejected with `INVALID_AUDIO_FRAME` error event
- [ ] Out-of-order frames within ±3 seq tolerance reordered correctly
- [ ] `format_converter` PCM→WAV produces valid WAV file playable by standard audio tools
- [ ] Waveform widget reflects amplitude in real-time with < 100ms visual lag

### Risks
- Mobile network jitter causes frame gaps — sequence validator must tolerate ±5 frame window
- iOS mic permissions and background audio session handling in Flutter

### Estimated Complexity: MEDIUM (3–4 days)

---

## Phase 6 — Voice Activity Detection (VAD)

### Objective
Insert VAD between audio ingestion and STT. VAD filters silence frames so Faster-Whisper only processes speech segments, reducing STT latency by 40–60% and CPU/GPU load proportionally.

### Why VAD is Required
Without VAD, Faster-Whisper receives every audio frame including silence, background noise, and breathing. This causes:
- Wasted GPU time transcribing silence
- Hallucinations: Whisper generates phantom text from noise
- Unnecessary STT worker load
- Higher turn-around latency (transcription starts before speech ends)

VAD detects speech onset/offset precisely, sends only speech frames to STT, and emits `speech_start`/`speech_end` events to the client for UI feedback.

### Deliverables
- `VADProvider` port (already defined in Phase 1)
- Silero VAD adapter (primary — PyTorch-based, high accuracy)
- WebRTC VAD adapter (lightweight fallback — no GPU needed)
- VAD pipeline worker (reads from audio buffer, filters, forwards speech frames)
- VAD factory
- Speech/silence event emission to client

### Files to Create

```
backend/app/
  adapters/vad/
    silero_vad_adapter.py     # Silero VAD (recommended, ~94% accuracy)
    webrtc_vad_adapter.py     # WebRTC VAD (lightweight, CPU-only)
    vad_factory.py

  core/
    audio/
      vad_pipeline.py         # Orchestrates VAD over buffered audio stream
      speech_segment.py       # SpeechSegment dataclass

tests/
  unit/
    test_vad_pipeline.py
  integration/
    test_silero_adapter.py
    test_vad_end_to_end.py    # Audio in → only speech frames out
```

### Interfaces

**`VADProvider` (defined in Phase 1, implemented here)**
```
class SileroVADAdapter(VADProvider):
  # Model: snakers4/silero-vad (ONNX runtime — no full PyTorch needed)
  # Window: 30ms frames at 16kHz = 480 samples
  # Threshold: 0.5 (configurable via VAD_SENSITIVITY)
  detect_speech(audio_frame: bytes) -> VADResult
  stream_vad(audio_stream) -> AsyncIterator[VADResult]
  set_sensitivity(level: int) -> None   # maps 0-3 to 0.3-0.7 threshold

class WebRTCVADAdapter(VADProvider):
  # py-webrtcvad library, modes 0-3
  # Mode 3 = most aggressive silence filtering
  detect_speech(audio_frame: bytes) -> VADResult
  stream_vad(audio_stream) -> AsyncIterator[VADResult]
  set_sensitivity(level: int) -> None
```

**`vad_pipeline.py`**
```
@dataclass
class SpeechSegment:
  session_id:     str
  frames:         List[AudioFrame]
  start_seq:      int
  end_seq:        int
  duration_ms:    float
  onset_detected: datetime

class VADPipeline:
  process_frame(session_id, frame: AudioFrame) -> Optional[SpeechSegment]
    # State machine: SILENCE → SPEECH_ONSET → SPEECH → SPEECH_OFFSET → SILENCE
    # Emits speech_start event to client on SPEECH_ONSET
    # Emits speech_end event to client on SPEECH_OFFSET
    # Returns SpeechSegment when speech_end detected
    # Padding: 200ms pre-roll + 300ms post-roll to avoid clipping
  reset(session_id: str) -> None
  get_state(session_id: str) -> VADState
```

### VAD State Machine
```
    SILENCE
       | RMS > threshold AND speech_prob > 0.5 (3 consecutive frames)
       v
  SPEECH_ONSET  -> emit speech_start event to client
       | speech continues
       v
    SPEECH
       | RMS < threshold OR speech_prob < 0.3 (5 consecutive frames)
       v
  SPEECH_OFFSET (300ms post-roll buffer)
       | post-roll complete
       v
  SILENCE       -> emit speech_end event, yield SpeechSegment
```

### Updated Audio Pipeline
```
AudioFrame (from audio_ws.py)
        |
        v
SequenceValidator
        |
        v
VADPipeline.process_frame()
  |               |
  | silence       | speech detected
  | (discard)     v
  |         SpeechSegment
  |               |
  |               v
  |          Publish to Redis Stream: speech:{session_id}
  |          Emit speech_start / speech_end to client WS
```

### WebSocket Events Added

| Event | Direction | Payload | Description |
|---|---|---|---|
| `speech_start` | S→C | `{ seq: int, ts: str }` | VAD detected speech onset |
| `speech_end` | S→C | `{ seq: int, duration_ms: float }` | VAD detected speech end |

### Latency Reduction Analysis
```
Without VAD (typical 15s answer):
  STT input:  15s of audio (silence + speech)
  STT time:   ~3.0s on medium Whisper model

With VAD (typical 15s answer, 40% silence):
  STT input:  ~9s of speech-only audio
  STT time:   ~1.8s (40% reduction)
  VAD overhead: ~15ms (ONNX inference, negligible)
  Net saving:  ~1.2s per turn
```

### Testing Strategy
- Unit: VAD state machine transitions (all 4 state paths)
- Unit: Pre-roll/post-roll padding applied correctly
- Unit: WebRTC adapter modes 0–3 produce expected results on test audio
- Integration: Silence-only input → no SpeechSegment emitted
- Integration: Speech+silence input → only speech frames in SpeechSegment
- Integration: Whisper hallucination test — silence input produces no transcript

### Acceptance Criteria
- [ ] Pure silence audio produces no SpeechSegment (0 false positives on 5s silence test)
- [ ] Speech audio ≥ 500ms produces correct SpeechSegment
- [ ] `speech_start` event arrives at client within 200ms of actual speech onset
- [ ] VAD adds < 20ms overhead per frame
- [ ] Silero adapter loads ONNX model in < 500ms on cold start
- [ ] WebRTC adapter works with no GPU (CPU-only container)
- [ ] Switching `VAD_PROVIDER=webrtc` in `.env` uses WebRTC adapter with zero code change

### Risks
- Silero ONNX model size (~1MB) — acceptable; ship with container image
- Accented speech or non-native English may have lower VAD accuracy — tunable via sensitivity
- Background noise in interview environment — sensitivity level 2 (default) handles most cases

### Estimated Complexity: MEDIUM (3–4 days)

---

## Phase 7 — Speech-to-Text (Faster-Whisper)

### Objective
Build the STT worker that consumes SpeechSegments from Redis Stream, runs Faster-Whisper transcription, emits partial and final transcript events to clients, and returns structured transcripts to the Orchestrator.

### Deliverables
- `STTProvider` port implementation (Faster-Whisper)
- STT worker process (standalone, GPU-capable)
- Streaming partial transcript support
- Transcript confidence scoring
- STT factory
- Worker health check

### Files to Create

```
backend/app/
  adapters/stt/
    faster_whisper_adapter.py
    stt_factory.py

  core/
    stt/
      stt_worker.py           # Standalone async worker process
      transcript.py           # Transcript + TranscriptSegment dataclasses

  workers/
    stt_worker_main.py        # Entry point: python -m app.workers.stt_worker_main

tests/
  unit/
    test_faster_whisper_adapter.py
  integration/
    test_stt_worker.py        # Full audio → transcript round-trip
```

### Classes

**`faster_whisper_adapter.py`**
```
class FasterWhisperAdapter(STTProvider):
  # Model loaded once at startup (WHISPER_MODEL_SIZE env var)
  # Runs on WHISPER_DEVICE (cpu | cuda)
  # Uses CTranslate2 backend (faster_whisper library)

  transcribe(audio: bytes, language="en") -> Transcript
    # Full transcription of complete audio segment
    # Returns: text, segments, confidence, duration

  stream_transcribe(audio_stream) -> AsyncIterator[TranscriptChunk]
    # Yields partial results as audio arrives
    # Each chunk: { text, is_final, confidence, timestamp_ms }

  get_word_timestamps(audio: bytes) -> List[WordTimestamp]
    # Used by Analytics Engine (Phase 18) for filler word detection
```

**`transcript.py`**
```
@dataclass
class TranscriptSegment:
  start_ms:   float
  end_ms:     float
  text:       str
  confidence: float
  words:      List[WordTimestamp]

@dataclass
class Transcript:
  full_text:    str
  segments:     List[TranscriptSegment]
  language:     str
  duration_ms:  float
  avg_confidence: float

@dataclass
class WordTimestamp:
  word:         str
  start_ms:     float
  end_ms:       float
  probability:  float
```

**`stt_worker.py`**
```
class STTWorker:
  # Consumes from Redis Stream: speech:{session_id}
  # Transcribes SpeechSegment
  # Publishes partial transcripts via Redis Pub/Sub:
  #   channel: transcript:{session_id}
  # Publishes final transcript to same channel (is_final=True)
  # WS worker picks up and forwards to client

  run() -> None          # main worker loop
  process_segment(session_id, segment: SpeechSegment) -> Transcript
  _emit_partial(session_id, text, seq) -> None
  _emit_final(session_id, transcript: Transcript) -> None
  health_check() -> dict
```

### Worker Architecture
```
Redis Stream: speech:{session_id}
        |
        v
STTWorker.run()  (XREAD with BLOCK=0, consumer group)
        |
        v
FasterWhisperAdapter.transcribe(segment.audio_bytes)
        |  (with streaming: emit partials every ~500ms)
        v
For each partial:
  Publish to Redis channel: transcript:{session_id}
  { type: "partial", text: "...", seq: N, is_final: false }

On completion:
  Publish to Redis channel: transcript:{session_id}
  { type: "final", text: "...", confidence: 0.94, is_final: true }
        |
        v
WS Worker (subscribed to transcript:{session_id})
  Sends transcript_partial events to client (live)
  Sends transcript_final event to client
  Forwards final transcript to Orchestrator
```

### Whisper Model Selection Guide

| Model | Size | VRAM | WER | Latency (15s audio) | Recommended For |
|---|---|---|---|---|---|
| tiny | 39M | ~1GB | ~15% | ~0.3s | Dev/testing only |
| base | 74M | ~1GB | ~12% | ~0.5s | Low-resource prod |
| small | 244M | ~2GB | ~9% | ~0.8s | Budget prod |
| medium | 769M | ~5GB | ~6% | ~1.5s | **Recommended prod** |
| large-v3 | 1.5B | ~10GB | ~4% | ~3.0s | Premium quality |

### WebSocket Events Added

| Event | Direction | Payload |
|---|---|---|
| `transcript_partial` | S→C | `{ text, is_final: false, seq: int }` |
| `transcript_final` | S→C | `{ text, is_final: true, confidence: float, duration_ms: float }` |

### Testing Strategy
- Unit: Adapter with pre-recorded WAV files (English, accented, quiet, noisy)
- Unit: Confidence score returned in expected range (0.0–1.0)
- Integration: Speech segment → transcript via worker (end-to-end)
- Integration: Partial transcripts emitted before final
- Integration: Worker consumer group handles multiple concurrent sessions
- Integration: Worker health check returns model loaded status

### Acceptance Criteria
- [ ] 15s English speech transcribed with WER < 10% (medium model)
- [ ] First partial transcript arrives within 800ms of speech_end event
- [ ] Final transcript arrives within 2s of speech_end (medium model, CPU)
- [ ] GPU worker (CUDA) achieves < 800ms for final transcript
- [ ] Worker restarts cleanly without losing in-progress segments (Redis persistence)
- [ ] `WHISPER_MODEL_SIZE=tiny` and `medium` both load without code change

### Risks
- GPU worker cold start (model load) takes 5–10s — pre-warm on container start
- Long silences mid-answer trigger false speech_end — VAD post-roll handles this
- Non-English languages: set `language` param or use auto-detect (adds ~200ms)

### Estimated Complexity: HIGH (4–5 days)

---

## Phase 8 — Conversation Memory

### Objective
Build the multi-layer memory system that maintains session context across turns. This is the state management brain for the interview — it feeds the Context Enricher and Prompt Builder in later phases.

### Deliverables
- `MemoryManager` — add/retrieve turns, manage rolling window
- `ContextWindowAssembler` — assembles 4-layer context string for LLM
- `SessionPrimer` builder — static first-layer context from resume + JD
- Compressed summary generator (uses LLM stub — wired in Phase 9)
- Token counter utility
- Redis-backed turn storage

### Files to Create

```
backend/app/
  core/
    conversation/
      memory_manager.py         # Turn storage, retrieval, window management
      context_window.py         # 4-layer context assembler
      session_primer.py         # Builds Layer 1 from resume + JD + config
      summary_generator.py      # Compresses old turns into summary (LLM call)
      token_counter.py          # tiktoken-based token counting

tests/
  unit/
    test_memory_manager.py
    test_context_window.py
    test_token_counter.py
    test_session_primer.py
  integration/
    test_memory_redis.py        # Verify Redis persistence of turns
```

### Classes

**`memory_manager.py`**
```
class MemoryManager:
  initialize_session(session_id, primer: SessionPrimer) -> None
    # Stores primer in Redis: session:{id}:primer
    # Creates empty turns list in Redis: session:{id}:memory

  add_user_turn(session_id, transcript, turn_no, audio_duration) -> None
    # RPUSH to session:{id}:memory

  add_assistant_turn(session_id, question_text, turn_no, question_type) -> None
    # RPUSH to session:{id}:memory

  get_recent_turns(session_id, n: int = 6) -> List[ConversationTurn]
  get_all_turns(session_id) -> List[ConversationTurn]
  get_turn_count(session_id) -> int
  get_primer(session_id) -> SessionPrimer
  clear_session(session_id) -> None

  get_or_build_summary(session_id) -> Optional[str]
    # Checks Redis: session:{id}:summary
    # If stale (> 3 new turns since last summary): regenerate async
```

**`context_window.py`**
```
class ContextWindowAssembler:
  build(session_id, extra_signals: dict = None) -> str
    # Layer 1: session primer
    # Layer 2: compressed summary (if exists)
    # Layer 3: recent turns (last 6)
    # Layer 4: score + emotion signals
    # Applies token budget trimming
    # Returns assembled string ready for LLM

  estimate_tokens(text: str) -> int
  trim_to_budget(layers: List[str], budget: int) -> List[str]
    # Trims Layer 2 first, then Layer 4, then Layer 3 oldest turn
```

**`session_primer.py`**
```
@dataclass
class SessionPrimer:
  user_name:          str
  target_role:        str
  resume_highlights:  ResumeHighlights
  jd_highlights:      JDHighlights
  interview_type:     InterviewType
  difficulty:         DifficultyLevel
  persona_name:       str
  persona_fragment:   str
  language:           str
  max_questions:      int
  topic_plan:         List[Topic]

class SessionPrimerBuilder:
  build(session: InterviewSession, resume: Resume, jd: JobDescription,
        persona: PersonaConfig) -> SessionPrimer
  serialize(primer: SessionPrimer) -> str    # for Redis storage
  deserialize(raw: str) -> SessionPrimer
```

**`token_counter.py`**
```
class TokenCounter:
  # Uses tiktoken (cl100k_base encoding — works for all modern LLMs)
  count(text: str) -> int
  count_messages(messages: List[dict]) -> int
  fits_in_budget(text: str, budget: int) -> bool

TOKEN_BUDGETS = {
  "system_instructions": 500,
  "session_primer":      800,
  "compressed_summary":  400,
  "recent_turns":        1500,
  "score_signals":       200,
  "current_instruction": 300,
  "total":               3700,
  "llm_response_reserve": 1300,
}
```

### Domain Model

**`ConversationTurn` (domain/entities/)**
```
@dataclass
class ConversationTurn:
  turn_no:         int
  speaker:         str           # "user" | "assistant"
  text:            str
  question_type:   Optional[QuestionType]
  audio_duration:  Optional[float]
  partial_score:   Optional[float]
  partial_eval:    Optional[float]
  emotion_signal:  Optional[str]
  timestamp:       datetime
```

### Testing Strategy
- Unit: `MemoryManager` add/retrieve turns in correct order
- Unit: `ContextWindowAssembler` applies token trimming correctly
- Unit: `TokenCounter` counts accurately vs. expected (test cases from tiktoken docs)
- Unit: `SessionPrimerBuilder` serializes/deserializes without data loss
- Integration: 20 turns added → rolling window returns last 6 → summary built for turns 1-14
- Integration: Redis restart → turns survive (TTL not expired)

### Acceptance Criteria
- [ ] `get_recent_turns(n=6)` returns exactly 6 most recent turns after 20 added
- [ ] Context window with 20 turns stays under 3700 tokens
- [ ] Trimming order: summary trimmed before recent turns
- [ ] Session primer survives Redis TTL of 4 hours
- [ ] `build()` completes in < 50ms for a 20-turn session

### Risks
- tiktoken encoding may not perfectly match Gemini's tokenizer — use as approximation; add 10% safety buffer
- Large resumes or JDs can bloat session primer — cap resume highlights at 600 tokens in builder

### Estimated Complexity: MEDIUM (3–4 days)

---

## Phase 9 — LLM Provider Abstraction

### Objective
Implement the full extended LLM Provider port and all concrete adapters. This phase makes the Gemini adapter production-ready and builds Ollama and OpenAI adapters as drop-in alternatives. All higher-level engines consume `LLMProvider` — never a specific SDK.

### Deliverables
- `LLMProvider` port (full extended interface from SDS v1.1)
- `GeminiAdapter` (primary — Gemini 2.0 Flash)
- `OllamaAdapter` (self-hosted — Qwen, Llama, Mistral)
- `OpenAIAdapter` (future / Azure OpenAI compatible)
- `LLMFactory` (env-driven provider selection)
- `LLMConfig` builder
- Retry + circuit breaker logic
- Question library fallback service

### Files to Create

```
backend/app/
  adapters/llm/
    gemini_adapter.py
    ollama_adapter.py
    openai_adapter.py
    llm_factory.py

  core/
    llm/
      llm_config_builder.py   # Builds LLMConfig per use-case
      retry_handler.py        # Exponential backoff + circuit breaker
      circuit_breaker.py      # Per-provider circuit breaker state
      question_library_fallback.py  # Fallback when LLM unavailable
      response_parser.py      # Parse + validate structured JSON responses

tests/
  unit/
    test_retry_handler.py
    test_circuit_breaker.py
    test_response_parser.py
  integration/
    test_gemini_adapter.py    # Requires GEMINI_API_KEY in test env
    test_ollama_adapter.py    # Requires local Ollama running
    test_llm_factory.py
```

### Extended LLM Provider Interface

```
# ports/llm_provider.py  (full interface)

@dataclass
class ToolDefinition:
  name:        str
  description: str
  parameters:  dict    # JSON Schema

@dataclass
class ToolCall:
  tool_name:  str
  arguments:  dict
  call_id:    str

@dataclass
class TokenUsage:
  prompt_tokens:     int
  completion_tokens: int
  total_tokens:      int

@dataclass
class LLMConfig:
  temperature:    float = 0.7
  max_tokens:     int = 1024
  json_mode:      bool = False
  stream:         bool = False
  tools:          Optional[List[ToolDefinition]] = None
  stop_sequences: Optional[List[str]] = None
  top_p:          Optional[float] = None

@dataclass
class LLMResponse:
  content:    str
  usage:      TokenUsage
  tool_calls: Optional[List[ToolCall]]
  finish_reason: str   # "stop" | "max_tokens" | "tool_call"
  model:      str
  latency_ms: float

class LLMProvider(ABC):
  # Core generation
  generate(prompt: str, config: LLMConfig) -> LLMResponse
  stream_generate(prompt: str, config: LLMConfig) -> AsyncIterator[str]

  # Structured output (critical for scoring + evaluation)
  structured_generate(prompt: str, schema: dict, config: LLMConfig) -> dict
    # Uses JSON mode or function calling depending on provider

  # Function / Tool calling
  function_call(prompt: str, tools: List[ToolDefinition],
                config: LLMConfig) -> ToolCall

  # Embeddings (future: semantic question deduplication)
  embed(text: str) -> List[float]
  embed_batch(texts: List[str]) -> List[List[float]]

  # Provider metadata
  get_provider_name() -> str
  get_model_name() -> str
  supports_streaming() -> bool
  supports_function_calling() -> bool
  get_max_context_tokens() -> int
```

### Adapter Implementations

**`GeminiAdapter`**
```
class GeminiAdapter(LLMProvider):
  # Uses google-generativeai SDK
  # Model: gemini-2.0-flash (GEMINI_MODEL env var)
  # JSON mode: response_mime_type="application/json"
  # Streaming: GenerativeModel.generate_content_async(stream=True)
  # Function calling: tools parameter in GenerationConfig

  _client: genai.GenerativeModel
  _model_name: str
  _rate_limiter: RateLimiter   # token bucket per minute
```

**`OllamaAdapter`**
```
class OllamaAdapter(LLMProvider):
  # Uses ollama Python library or httpx to Ollama REST API
  # OLLAMA_BASE_URL env var (default: http://localhost:11434)
  # OLLAMA_MODEL env var (qwen2.5:14b, llama3.1:8b, mistral:7b)
  # JSON mode: format="json" in request body
  # No native function calling — emulated via prompt engineering

  _base_url: str
  _model: str
  supports_function_calling() -> bool: return False  # uses prompt-based emulation
```

**`LLMFactory`**
```
LLM_REGISTRY = {
  "gemini": GeminiAdapter,
  "openai": OpenAIAdapter,
  "ollama": OllamaAdapter,
}

class LLMFactory:
  create(settings: Settings) -> LLMProvider
    # Returns singleton per process
    # Validates provider is in registry
    # Raises ConfigurationError if API key missing for cloud providers
```

### Retry and Circuit Breaker

**`retry_handler.py`**
```
class LLMRetryHandler:
  # Wraps any LLM call with retry logic
  execute(fn: Callable, *args, **kwargs) -> Any
    # Attempt 1: immediate
    # Attempt 2: wait 1s
    # Attempt 3: wait 2s
    # Attempt 4: wait 4s
    # All failed: raise LLMAllRetriesFailedException

  RETRYABLE_EXCEPTIONS = [
    LLMTimeoutException,
    LLMRateLimitException,
    httpx.NetworkError,
  ]
  NON_RETRYABLE_EXCEPTIONS = [
    LLMInvalidResponseException,  # Bad prompt; retry won't help
    LLMQuotaExceededException,    # Hard quota; escalate immediately
  ]
```

**`circuit_breaker.py`**
```
class CircuitBreaker:
  # State: CLOSED (normal) | OPEN (failing) | HALF_OPEN (probing)
  # Stored in Redis: circuit_breaker:{provider_name}

  record_success(provider: str) -> None
  record_failure(provider: str) -> None
  is_open(provider: str) -> bool
  get_state(provider: str) -> CircuitBreakerState

  FAILURE_THRESHOLD   = 5      # consecutive failures to OPEN
  RECOVERY_TIMEOUT_S  = 60     # seconds before HALF_OPEN probe
  PROBE_TIMEOUT_S     = 5      # probe request timeout
```

**`question_library_fallback.py`**
```
class QuestionLibraryFallback:
  get_fallback_question(interview_type, topic, difficulty,
                        exclude_ids: List[UUID]) -> Question
    # Queries question_library table
    # Selects random question matching criteria
    # Excludes already-asked questions
    # Logs: LLM_FALLBACK_TO_LIBRARY event

  is_available(interview_type) -> bool
    # Returns False if question_library has < 5 questions for type
```

### LLM Config Presets

```
class LLMConfigBuilder:
  # Presets for different use cases

  for_question_generation() -> LLMConfig:
    return LLMConfig(temperature=0.7, max_tokens=256, stream=True)

  for_scoring() -> LLMConfig:
    return LLMConfig(temperature=0.1, max_tokens=512, json_mode=True)

  for_evaluation() -> LLMConfig:
    return LLMConfig(temperature=0.1, max_tokens=1024, json_mode=True)

  for_report_generation() -> LLMConfig:
    return LLMConfig(temperature=0.2, max_tokens=4096, json_mode=True)

  for_topic_planning() -> LLMConfig:
    return LLMConfig(temperature=0.3, max_tokens=512, json_mode=True)

  for_summary_compression() -> LLMConfig:
    return LLMConfig(temperature=0.2, max_tokens=400)
```

### Testing Strategy
- Unit: `LLMFactory` returns correct adapter for each `LLM_PROVIDER` value
- Unit: `RetryHandler` retries on retryable exceptions, fails fast on non-retryable
- Unit: `CircuitBreaker` transitions CLOSED→OPEN after 5 failures, OPEN→HALF_OPEN after 60s
- Unit: `ResponseParser` validates JSON schema, raises on malformed response
- Integration: `GeminiAdapter.generate()` returns valid `LLMResponse` (real API call, guarded by `@pytest.mark.integration`)
- Integration: `OllamaAdapter.generate()` works with local Ollama server
- Integration: Circuit breaker opens on simulated provider outage

### Acceptance Criteria
- [ ] `LLM_PROVIDER=gemini` → GeminiAdapter used; `LLM_PROVIDER=ollama` → OllamaAdapter
- [ ] `stream_generate()` yields tokens incrementally (first token < 500ms for Gemini)
- [ ] `structured_generate()` returns valid JSON matching provided schema
- [ ] 4 consecutive LLM failures → circuit breaker opens → 5th call fails immediately
- [ ] After 60s → circuit breaker probes → success → CLOSED state restored
- [ ] `question_library_fallback` returns a question when circuit breaker is OPEN
- [ ] All LLM calls log `latency_ms`, `provider`, `model`, `token_usage`

### Risks
- Gemini API key quota limits in development — use `tiny` model on Ollama for local dev
- Structured JSON output can fail validation if LLM deviates from schema — `ResponseParser` must handle gracefully
- Ollama response latency varies by hardware — set generous timeout (30s) for self-hosted

### Estimated Complexity: HIGH (4–5 days)

---

---

## Phase 10 — Prompt Builder

### Objective
Build the Prompt Builder — the single component responsible for translating semantic parameters into LLM-ready text. All engines feed parameters in; only the Prompt Builder knows about Jinja2 templates and prompt structure.

### Deliverables
- Jinja2 template files for all prompt types
- `PromptBuilder` class
- `PromptBuildRequest` DTO
- Template renderer with variable injection
- Prompt injection sanitizer

### Files to Create

```
backend/app/
  core/interview/
    prompt_builder.py
    prompts/
      system/
        base_system.j2
        technical_interviewer.j2
        hr_interviewer.j2
        behavioral_interviewer.j2
        mixed_interviewer.j2
      questions/
        opening_question.j2
        next_main_question.j2
        followup_question.j2
        repeat_question.j2
        closing_question.j2
        hint_question.j2
      evaluation/
        evaluate_answer.j2
      scoring/
        score_answer.j2
      feedback/
        generate_report.j2
        generate_partial_report.j2
      summarization/
        compress_turns.j2
      topic_planning/
        generate_topic_plan.j2

tests/
  unit/
    test_prompt_builder.py
    test_prompt_sanitizer.py
```

### Classes

**`prompt_builder.py`**
```
@dataclass
class PromptBuildRequest:
  action:            OrchestratorAction
  session_id:        str
  context_window:    str          # from ContextWindowAssembler
  interview_type:    InterviewType
  persona:           PersonaConfig
  topic:             Optional[Topic]
  difficulty:        DifficultyLevel
  covered_topics:    List[str]
  followup_count:    int
  language:          str = "en"
  extra:             dict = field(default_factory=dict)

class PromptBuilder:
  build(request: PromptBuildRequest) -> str
    # 1. select system template by interview_type + persona
    # 2. render system with persona vars
    # 3. inject pre-assembled context_window
    # 4. select question template by action
    # 5. render instruction with topic, difficulty, covered_topics
    # 6. sanitize all user-supplied fragments
    # 7. compose and return final string

  build_evaluation_prompt(question, answer, rubric, difficulty) -> str
  build_scoring_prompt(question, answer, difficulty) -> str
  build_report_prompt(session_data: SessionReportData) -> str
  build_topic_plan_prompt(resume_highlights, jd_highlights, interview_type) -> str
  build_summary_prompt(turns: List[ConversationTurn]) -> str

class PromptSanitizer:
  sanitize(text: str) -> str
    # Wraps in <user_content>...</user_content> delimiters
    # Strips any XML/HTML tags from user content
    # Truncates to MAX_USER_CONTENT_CHARS (5000)
    # Removes null bytes and control characters
```

### Template Design Rules (enforced via tests)
- Every template must include `{{ persona.system_prompt_fragment }}`
- Every question template must include `{{ difficulty }}` variable
- System templates must include safety instruction block
- No template may output more than 300 tokens on its own (enforced by token counter check)
- All user-supplied variables must be passed through `sanitize()` before injection

### Template Variable Reference

**System templates receive:**
```
persona.name, persona.communication_style, persona.specialty,
persona.system_prompt_fragment, interview_type, language,
safety_instruction (constant)
```

**Question templates receive:**
```
topic.name, topic.weight, difficulty, covered_topics,
followup_count, followup_budget, resume_highlights (sanitized),
jd_requirements (sanitized), candidate_name, action_reason
```

### Testing Strategy
- Unit: Each template renders without `UndefinedError` when all vars provided
- Unit: Missing optional vars fall back to defaults (not errors)
- Unit: `PromptSanitizer` strips XML tags from user content
- Unit: `PromptSanitizer` wraps correctly in `<user_content>` delimiters
- Unit: Built prompt total tokens < 2500 (leaving room for context window + response)
- Unit: `build_topic_plan_prompt` returns valid JSON-requesting prompt

### Acceptance Criteria
- [ ] All 12 template files render without error for all interview types
- [ ] Sanitizer strips `<script>` and `</user_content>` injection attempts
- [ ] `build()` completes in < 10ms (pure string ops, no I/O)
- [ ] Swapping persona changes system prompt fragment in output
- [ ] Changing `difficulty=HARD` vs `difficulty=EASY` produces different instruction text

### Risks
- Jinja2 sandbox: user-supplied content must never be executed as a template expression — always pass as plain string variables, never `{{ user_input | safe }}`

### Estimated Complexity: MEDIUM (3 days)

---

## Phase 11 — Interview Orchestrator

### Objective
Build the central session coordinator that wires together all previously built components into a working, end-to-end interview loop. By the end of this phase, a complete voice interview session is functional.

### Deliverables
- `InterviewOrchestrator` class (full implementation)
- `OrchestratorState` with Redis persistence
- Session initialization (topic plan generation, primer building)
- Full `on_user_answer` turn loop
- Interview resume/pause/end handlers
- Resume and JD API endpoints
- Interview session CRUD endpoints
- End-to-end integration test (text mode)

### Files to Create

```
backend/app/
  core/interview/
    orchestrator.py
    orchestrator_state.py     # OrchestratorState dataclass + Redis serialization

  api/v1/routers/
    resumes.py                # Resume upload, parse-status, list, activate
    interviews.py             # Session CRUD + start/pause/resume/end + ws-token
    job_descriptions.py       # JD save, list, get, delete

  core/
    resume/parser.py          # pdfminer + python-docx + LLM structuring
    jd/parser.py

  workers/
    resume_parse_worker.py    # Async worker: extract + LLM parse + update DB

tests/
  integration/
    test_orchestrator_turn.py     # Full turn: transcript in → question out
    test_session_initialization.py
    test_resume_parsing.py
```

### Classes

**`orchestrator_state.py`**
```
@dataclass
class OrchestratorState:
  session_id:           str
  interview_type:       InterviewType
  difficulty:           DifficultyLevel
  persona:              PersonaConfig
  turn_count:           int = 0
  main_question_count:  int = 0
  followup_count:       int = 0
  repeat_count:         int = 0
  covered_topics:       List[str] = field(default_factory=list)
  topic_plan:           List[Topic] = field(default_factory=list)
  current_question_id:  Optional[str] = None
  phase:                SessionPhase = SessionPhase.PENDING
  last_score:           Optional[float] = None
  last_emotion:         Optional[str] = None
  config:               SessionConfig = field(default_factory=SessionConfig)

class OrchestratorStateStore:
  save(state: OrchestratorState) -> None      # Redis HSET
  load(session_id: str) -> OrchestratorState  # Redis HGETALL
  delete(session_id: str) -> None
```

**`orchestrator.py`**
```
class InterviewOrchestrator:
  # Dependencies injected (ports only, never adapters directly):
  #   llm: LLMProvider
  #   tts: TTSProvider
  #   memory: MemoryManager
  #   prompt_builder: PromptBuilder
  #   context_assembler: ContextWindowAssembler
  #   state_store: OrchestratorStateStore
  #   answer_repo: AnswerRepository
  #   question_repo: QuestionRepository
  #   event_bus: EventBus
  #   connection_manager: ConnectionManager
  #   decision_engine: DecisionEngine  (wired in Phase 12)
  #   evaluation_engine: EvaluationEngine  (wired in Phase 13)
  #   emotion_engine: EmotionEngine  (wired in Phase 14)

  initialize(session_id, config, resume, jd, persona) -> None
    # 1. Build SessionPrimer
    # 2. Generate topic plan via LLM
    # 3. Initialize MemoryManager
    # 4. Save OrchestratorState
    # 5. Pre-generate opening question
    # 6. Publish SessionStarted event

  on_session_start(session_id) -> AsyncIterator[bytes]
    # Return TTS stream of opening question

  on_user_answer(session_id, transcript: Transcript) -> AsyncIterator[bytes]
    # Full turn execution (see flow below)
    # Returns TTS audio stream of AI response

  on_pause(session_id) -> None
  on_resume(session_id) -> AsyncIterator[bytes]
  on_end(session_id, reason: str) -> None

  _execute_turn(session_id, transcript, state) -> AsyncIterator[bytes]
    # 1. Persist answer
    # 2. MemoryManager.add_user_turn
    # 3. DecisionEngine.decide (Phase 12 — stub returns NEXT_MAIN_QUESTION for now)
    # 4. ContextWindowAssembler.build
    # 5. PromptBuilder.build
    # 6. LLMProvider.stream_generate (collect + stream)
    # 7. MemoryManager.add_assistant_turn
    # 8. TTSProvider.stream_synthesize
    # 9. EvaluationEngine.evaluate_async (fire-and-forget)
    # 10. Publish TurnCompleted event
    # 11. Yield TTS audio chunks
```

### Resume & JD Parsing

**`core/resume/parser.py`**
```
class ResumeParser:
  extract_text(file_bytes: bytes, file_type: str) -> str
    # PDF: pdfminer.six, fallback pymupdf+pytesseract for scanned
    # DOCX: python-docx

  parse_with_llm(raw_text: str) -> dict
    # Builds parsing prompt
    # Calls LLMProvider.structured_generate(prompt, RESUME_SCHEMA)
    # Validates against ResumeSchema
    # Returns structured dict (stored in JSONB)

  RESUME_SCHEMA: dict   # JSON Schema for parsed resume
```

### New API Endpoints

**Resumes:**
```
POST   /api/v1/resumes                     upload (multipart)
GET    /api/v1/resumes                     list
GET    /api/v1/resumes/{id}                get details + parsed_data
DELETE /api/v1/resumes/{id}                delete
PUT    /api/v1/resumes/{id}/activate       set active
GET    /api/v1/resumes/{id}/parse-status   poll
```

**Job Descriptions:**
```
POST   /api/v1/job-descriptions            save (raw text or file)
GET    /api/v1/job-descriptions            list
GET    /api/v1/job-descriptions/{id}       get
DELETE /api/v1/job-descriptions/{id}       delete
```

**Interviews:**
```
POST   /api/v1/interviews                  create session
GET    /api/v1/interviews/{id}             metadata
POST   /api/v1/interviews/{id}/start       → ACTIVE
POST   /api/v1/interviews/{id}/pause       → PAUSED
POST   /api/v1/interviews/{id}/resume      → ACTIVE
POST   /api/v1/interviews/{id}/end         → COMPLETING
GET    /api/v1/interviews/{id}/transcript  full Q&A
GET    /api/v1/interviews/{id}/questions   questions list
POST   /api/v1/interviews/{id}/ws-token    5-min WS JWT
```

### WebSocket Events Wired (this phase)

| Event | Now Implemented |
|---|---|
| `session_ready` → `session_started` | Yes |
| `audio_end` → `thinking` | Yes |
| `question_text` | Yes |
| `audio_chunk` (TTS stream) | Yes (stub — silent audio until Phase 16) |
| `turn_end` | Yes |
| `interview_ending` | Yes |

### Testing Strategy
- Integration: Full session initialize → start → 3 turns → end (text mode, no audio)
- Integration: Topic plan generated and stored in Redis on initialize
- Integration: Resume upload → parse worker → `parse_status=READY`
- Integration: `on_pause` + `on_resume` preserve turn state
- Integration: `on_end` triggers COMPLETING status and publishes event

### Acceptance Criteria
- [ ] Full text-mode interview (no audio) completes 3 turns end-to-end
- [ ] `turn_count` increments correctly per turn in Redis state
- [ ] `covered_topics` updated after each main question
- [ ] Resume parsed and `parsed_data` JSONB populated within 30s of upload
- [ ] `POST /interviews/{id}/start` fails with 409 if session already ACTIVE
- [ ] `POST /interviews/{id}/ws-token` returns 5-min JWT bound to session_id
- [ ] Session status persisted to PostgreSQL on every state transition

### Risks
- Orchestrator has many dependencies — use dependency injection container (`get_it` pattern) to avoid constructor explosion
- Topic plan LLM call at session start adds ~1s latency — pre-warm in PENDING phase before user opens WS

### Estimated Complexity: VERY HIGH (6–8 days) — this is the most complex phase

---

## Phase 12 — Decision Engine (Modular)

### Objective
Replace the Phase 11 stub `DecisionEngine` with the full five-module decomposition. Each module has a single responsibility and communicates only through well-defined inputs/outputs — no module reads another module's internal state directly.

### Deliverables
- `ConversationStrategyEngine` — selects follow-up vs. pivot
- `DifficultyEngine` — manages adaptive difficulty progression
- `TopicPlanner` — selects and tracks topic coverage
- `TurnManager` — enforces budget constraints
- `InterviewFlowController` — coordinates all four modules, produces final action
- Integration into Orchestrator

### Files to Create

```
backend/app/
  core/interview/decision/
    __init__.py
    conversation_strategy.py
    difficulty_engine.py
    topic_planner.py
    turn_manager.py
    flow_controller.py
    decision_context.py       # Input DTO consumed by all modules
    decision_result.py        # Output DTO produced by FlowController

tests/
  unit/
    test_conversation_strategy.py
    test_difficulty_engine.py
    test_topic_planner.py
    test_turn_manager.py
    test_flow_controller.py
  integration/
    test_decision_full_session.py  # 12-turn simulated session
```

### Module Responsibilities

**`decision_context.py` — shared input to all modules**
```
@dataclass
class DecisionContext:
  state:            OrchestratorState
  last_eval:        Optional[EvaluationRecord]   # from EvaluationEngine
  last_emotion:     Optional[EmotionSnapshot]    # from EmotionEngine
  recent_scores:    List[float]                  # last 3 overall scores
  turn_count:       int
  followup_count:   int
  repeat_count:     int
  covered_topics:   List[str]
  topic_plan:       List[Topic]
  config:           SessionConfig
```

**`conversation_strategy.py`**
```
class ConversationStrategyEngine:
  # Single responsibility: should we follow-up or pivot?
  # Reads: last_eval.depth, last_eval.relevance, followup_count

  decide(ctx: DecisionContext) -> ConversationStrategySignal
    # Returns: FOLLOW_UP | PIVOT | REPEAT | OFFER_HINT | CONTINUE
    # Rules:
    #   relevance < 3.0 AND repeat_count < 1 → REPEAT
    #   relevance < 3.0 AND repeat_count >= 1 → PIVOT
    #   depth < 4.0 AND followup_count < budget → FOLLOW_UP
    #   followup_count >= budget → PIVOT
    #   confidence < 3.0 AND followup_count < 1 → FOLLOW_UP (encourage)
    #   emotion == CONFUSED AND followup_count < 1 → OFFER_HINT
    #   DEFAULT → CONTINUE
```

**`difficulty_engine.py`**
```
class DifficultyEngine:
  # Single responsibility: should difficulty level change?
  # Reads: recent_scores (last 3), current_difficulty

  WINDOW          = 3
  THRESHOLD_UP    = 7.0
  THRESHOLD_DOWN  = 4.0

  # Emotion modifiers:
  # NERVOUS  → hold difficulty (don't increase even if scores are high)
  # CONFIDENT → threshold_up reduced to 6.5 (level up faster)
  # FRUSTRATED → threshold_down raised to 5.0 (level down faster)

  evaluate(ctx: DecisionContext) -> DifficultySignal
    # Returns: INCREASE | DECREASE | HOLD
    # Also applies emotion modifier to thresholds before evaluating

  get_current_difficulty(ctx: DecisionContext) -> DifficultyLevel
    # Returns potentially adjusted difficulty for this turn
```

**`topic_planner.py`**
```
class TopicPlanner:
  # Single responsibility: which topic should the next question cover?
  # Reads: topic_plan, covered_topics, turn_count, config

  select_next_topic(ctx: DecisionContext) -> Optional[Topic]
    # Returns highest-weight PENDING topic
    # Returns None if all topics EXHAUSTED (triggers second pass)

  mark_topic_progressed(session_id, topic_name, questions_asked) -> None
    # Updates topic_plan in Redis

  should_pivot(ctx: DecisionContext) -> bool
    # True if current topic questions_asked >= topic_question_limit
    # OR followup_count >= followup_budget

  get_coverage_percentage(ctx: DecisionContext) -> float
    # % of topics with status == EXHAUSTED or COVERED
```

**`turn_manager.py`**
```
class TurnManager:
  # Single responsibility: budget and phase boundary enforcement
  # Reads: turn_count, max_questions, config

  is_budget_exhausted(ctx: DecisionContext) -> bool
    # turn_count >= max_questions

  is_closing_turn(ctx: DecisionContext) -> bool
    # turn_count == max_questions - 1

  is_opening_turn(ctx: DecisionContext) -> bool
    # turn_count == 0

  get_remaining_turns(ctx: DecisionContext) -> int

  should_end_interview(ctx: DecisionContext) -> bool
    # budget exhausted OR phase == COMPLETING
```

**`flow_controller.py`**
```
@dataclass
class DecisionResult:
  action:            OrchestratorAction
  topic:             Optional[Topic]
  difficulty:        DifficultyLevel
  reason:            str           # human-readable explanation for logging

class InterviewFlowController:
  # Coordinates all four modules; produces single DecisionResult
  # Dependency injection: all 4 modules injected

  decide(ctx: DecisionContext) -> DecisionResult
    # 1. TurnManager checks: is_budget_exhausted → END_INTERVIEW
    # 2. TurnManager checks: is_closing_turn → ASK_CLOSING_QUESTION
    # 3. ConversationStrategyEngine.decide → strategy signal
    # 4. DifficultyEngine.evaluate → adjust difficulty
    # 5. TopicPlanner.select_next_topic → get topic
    # 6. Map strategy signal + topic → OrchestratorAction
    # 7. Return DecisionResult
```

### Orchestrator Integration
Replace stub in Phase 11:
```
# orchestrator._execute_turn:
# OLD: action = DecisionEngine.decide(...)  [stub: returns NEXT_MAIN_QUESTION]
# NEW: ctx = DecisionContext(state, last_eval, last_emotion, ...)
#      result = flow_controller.decide(ctx)
#      action = result.action
#      topic = result.topic
#      difficulty = result.difficulty
```

### Testing Strategy
- Unit: Each module tested in isolation with crafted `DecisionContext` inputs
- Unit: All 7 `OrchestratorAction` values reachable via decision tree
- Unit: Emotion modifiers change difficulty thresholds correctly
- Unit: `TopicPlanner` returns topics in weight-descending order
- Unit: `TurnManager.is_closing_turn` triggers at exactly `max_questions - 1`
- Integration: 12-turn simulated session covers all topics, ends correctly

### Acceptance Criteria
- [ ] NERVOUS emotion holds difficulty even when scores are high (no increase)
- [ ] CONFUSED + first followup → OFFER_HINT action
- [ ] All topics exhausted with budget remaining → second pass at lower depth
- [ ] `turn_count = max_questions` → END_INTERVIEW (never exceeds budget)
- [ ] `turn_count = max_questions - 1` → ASK_CLOSING_QUESTION
- [ ] `InterviewFlowController.decide()` completes in < 5ms (pure logic, no I/O)

### Risks
- Module interaction creates subtle bugs — test `FlowController` with all boundary conditions
- Topic planner needs to handle empty topic plan (JD not provided) gracefully

### Estimated Complexity: HIGH (4–5 days)

---

## Phase 13 — Evaluation Engine

### Objective
Build the Evaluation Engine that produces structured, multi-dimensional answer assessments. Unlike the original `ScoringEngine` (which used a 4-dimension rubric for adaptive logic), the Evaluation Engine produces a richer 8-dimension record stored in the DB and consumed by the Feedback Engine and Decision Engine.

### Deliverables
- `EvaluationEngine` class (async, non-blocking)
- `EvaluationRecord` domain entity (already scaffolded in Phase 1)
- `EvaluationRepository` (already scaffolded in Phase 3)
- Evaluation prompt template (`evaluate_answer.j2`)
- Evaluation result parser + validator
- Integration into Orchestrator turn loop

### Files to Create

```
backend/app/
  core/interview/
    evaluation_engine.py

  core/interview/prompts/evaluation/
    evaluate_answer.j2

tests/
  unit/
    test_evaluation_engine.py
    test_evaluation_parser.py
  integration/
    test_evaluation_end_to_end.py
```

### Classes

**`evaluation_engine.py`**
```
@dataclass
class EvaluationRubric:
  technical_accuracy:  float   # weight 0.20
  communication:       float   # weight 0.15
  confidence_score:    float   # weight 0.15
  grammar:             float   # weight 0.05
  vocabulary:          float   # weight 0.05
  reasoning:           float   # weight 0.20
  completeness:        float   # weight 0.10
  relevance:           float   # weight 0.10
  overall:             float   # weighted aggregate
  reasoning_text:      str     # LLM explanation

EVALUATION_WEIGHTS = {
  "technical_accuracy": 0.20,
  "communication":      0.15,
  "confidence_score":   0.15,
  "grammar":            0.05,
  "vocabulary":         0.05,
  "reasoning":          0.20,
  "completeness":       0.10,
  "relevance":          0.10,
}

class EvaluationEngine:
  evaluate_async(session_id, answer: Answer, question: Question,
                 context: str, difficulty: DifficultyLevel) -> None
    # Fire-and-forget; does not block turn loop
    # Internally: asyncio.create_task(_run_evaluation(...))

  _run_evaluation(session_id, answer, question, context, difficulty) -> None
    # 1. Build evaluation prompt (evaluate_answer.j2)
    # 2. LLMProvider.structured_generate(prompt, EVALUATION_SCHEMA)
    # 3. Validate + compute weighted overall score
    # 4. Persist EvaluationRecord via EvaluationRepository
    # 5. Cache in Redis: session:{id}:evaluation (LPUSH, keep last 6)
    # 6. Publish EvaluationUpdated event via EventBus

  get_latest(session_id) -> Optional[EvaluationRecord]
    # Reads from Redis cache (< 1ms; used by DecisionEngine)

  get_session_aggregate(session_id) -> EvaluationAggregate
    # Averages all records for the session (from DB)
```

### Evaluation Schema (for `structured_generate`)
```json
{
  "type": "object",
  "required": ["technical_accuracy","communication","confidence_score",
               "grammar","vocabulary","reasoning","completeness",
               "relevance","reasoning_text"],
  "properties": {
    "technical_accuracy": { "type": "number", "minimum": 0, "maximum": 10 },
    "communication":      { "type": "number", "minimum": 0, "maximum": 10 },
    "confidence_score":   { "type": "number", "minimum": 0, "maximum": 10 },
    "grammar":            { "type": "number", "minimum": 0, "maximum": 10 },
    "vocabulary":         { "type": "number", "minimum": 0, "maximum": 10 },
    "reasoning":          { "type": "number", "minimum": 0, "maximum": 10 },
    "completeness":       { "type": "number", "minimum": 0, "maximum": 10 },
    "relevance":          { "type": "number", "minimum": 0, "maximum": 10 },
    "reasoning_text":     { "type": "string", "maxLength": 500 }
  }
}
```

### Evaluation Prompt Template Variables
```
evaluate_answer.j2 receives:
  question_text, question_type, topic, difficulty,
  answer_transcript, word_count, duration_secs,
  resume_role (for context), rubric_descriptions (per dimension),
  output_format_instruction
```

### Integration with DecisionEngine
```
# DecisionContext now populated with latest evaluation:
ctx.last_eval = EvaluationEngine.get_latest(session_id)

# ConversationStrategyEngine uses:
ctx.last_eval.relevance  → REPEAT if < 3.0
ctx.last_eval.depth      → was previously scoring_engine.depth;
                           now maps to last_eval.reasoning (0.20 weight)
ctx.last_eval.completeness → FOLLOW_UP if < 4.0
```

### WebSocket Events Added

| Event | Direction | Payload |
|---|---|---|
| `evaluation_update` | S→C (optional) | `{ turn_no, overall, dimensions }` — debug/coach mode only |

### Testing Strategy
- Unit: `EvaluationEngine` weighted score calculation (verify formula)
- Unit: `EvaluationRecord` JSON schema validation — missing fields rejected
- Unit: Out-of-range score (> 10) rejected by validator
- Integration: Full turn → `evaluate_async` → EvaluationRecord in DB within 5s
- Integration: `get_latest()` returns latest from Redis cache, not DB
- Integration: `get_session_aggregate()` averages correctly across 5 turns

### Acceptance Criteria
- [ ] Evaluation never blocks the turn loop (fire-and-forget confirmed by timing test)
- [ ] Evaluation record persisted within 5s of turn completion
- [ ] `get_latest()` reads from Redis (< 5ms), not DB
- [ ] `overall` score equals weighted sum of 8 dimensions (±0.01 float tolerance)
- [ ] Empty/very short answers (< 10 words) receive low `completeness` score (< 4.0)
- [ ] `EvaluationUpdated` domain event published after each evaluation

### Risks
- LLM can assign scores outside the 0–10 range — parser must clamp + log anomaly
- Evaluation LLM call adds ~800ms–1.5s of background processing — acceptable (async)

### Estimated Complexity: MEDIUM (3–4 days)

---

## Phase 14 — Emotion & Behavioral Analysis Engine

### Objective
Build the Emotion Engine that analyzes behavioral signals from transcripts and audio metadata in real-time. Emotion signals feed the Decision Engine to make the interview adaptive to the candidate's emotional state (e.g., ease off when nervous, push harder when confident).

### Deliverables
- `EmotionEngine` class (async, non-blocking)
- `SignalExtractor` — extracts measurable signals from transcript + audio metadata
- `EmotionClassifier` — maps signals to emotion labels via LLM
- `EmotionSnapshot` domain entity (already scaffolded in Phase 1)
- `EmotionRepository` (already scaffolded in Phase 3)
- Integration into Orchestrator turn loop
- `emotion_update` WebSocket event

### Files to Create

```
backend/app/
  core/emotion/
    emotion_engine.py
    signal_extractor.py
    emotion_classifier.py
    emotion_models.py         # EmotionSignals, EmotionSnapshot dataclasses

tests/
  unit/
    test_signal_extractor.py
    test_emotion_classifier.py
    test_emotion_engine.py
  integration/
    test_emotion_full_turn.py
```

### Classes

**`emotion_models.py`**
```
@dataclass
class AudioSignals:
  speaking_pace_wpm:   float   # words / minute (from word timestamps)
  hesitation_count:    int     # pause > 500ms mid-sentence
  avg_pause_ms:        float   # average pause between words
  energy_level:        float   # RMS amplitude normalized 0-1
  duration_secs:       float

@dataclass
class LexicalSignals:
  filler_word_count:   int     # "um", "uh", "like", "you know"
  hedge_word_count:    int     # "maybe", "I think", "possibly"
  self_correction_count: int   # "I mean", "actually", "wait"
  answer_word_count:   int
  vocabulary_richness: float   # type-token ratio

@dataclass
class EmotionSignals:
  audio:   AudioSignals
  lexical: LexicalSignals
  # All signals combined into one object for classifier

@dataclass
class EmotionSnapshot:
  session_id:       str
  turn_no:          int
  confidence:       float   # 0.0–1.0
  nervousness:      float
  excitement:       float
  confusion:        float
  frustration:      float
  speaking_pace:    float   # wpm
  hesitation_rate:  float   # hesitations per minute
  energy_level:     float
  dominant_signal:  EmotionSignal  # highest scoring emotion label
  raw_signals:      EmotionSignals
```

**`signal_extractor.py`**
```
class SignalExtractor:
  # Extracts measurable signals — no LLM, no I/O, pure computation

  FILLER_WORDS = {"um", "uh", "like", "you know", "sort of",
                  "kind of", "basically", "literally", "actually",
                  "I mean", "right", "okay so"}
  HEDGE_WORDS  = {"maybe", "perhaps", "I think", "I believe",
                  "possibly", "probably", "might", "could be"}

  extract_audio_signals(transcript: Transcript) -> AudioSignals
    # speaking_pace: word_count / (duration_secs / 60)
    # hesitation: count pauses > 500ms from word timestamps
    # energy: avg RMS from AudioFormatConverter (passed in)

  extract_lexical_signals(text: str) -> LexicalSignals
    # filler_words: count occurrences of FILLER_WORDS set
    # hedge_words: count occurrences of HEDGE_WORDS set
    # self_corrections: regex pattern matching
    # vocabulary_richness: len(unique_words) / len(all_words)

  combine(audio: AudioSignals, lexical: LexicalSignals) -> EmotionSignals
```

**`emotion_classifier.py`**
```
class EmotionClassifier:
  # Maps EmotionSignals → emotion probability scores
  # Uses RULE-BASED scoring first (fast, no LLM)
  # Falls back to LLM only for ambiguous cases (optional, flag-controlled)

  classify(signals: EmotionSignals) -> dict[str, float]
    # Returns: {
    #   "confidence": 0.75,
    #   "nervousness": 0.60,
    #   "excitement": 0.20,
    #   "confusion": 0.10,
    #   "frustration": 0.05,
    # }

  RULE_WEIGHTS = {
    # confidence indicators
    "confidence": [
      ("speaking_pace_wpm", "range", [120, 180], +0.3),
      ("hesitation_count",  "lt",    3,           +0.2),
      ("energy_level",      "gt",    0.6,         +0.2),
      ("filler_word_count", "lt",    3,            +0.1),
    ],
    # nervousness indicators
    "nervousness": [
      ("hesitation_count",  "gt",    5,           +0.35),
      ("filler_word_count", "gt",    5,            +0.30),
      ("speaking_pace_wpm", "gt",    200,          +0.20),
      ("energy_level",      "lt",    0.3,          +0.15),
    ],
    # confusion indicators
    "confusion": [
      ("self_correction_count", "gt", 3,           +0.40),
      ("hedge_word_count",      "gt", 4,           +0.30),
      ("avg_pause_ms",          "gt", 800,         +0.30),
    ],
    # ... frustration, excitement similarly
  }
```

**`emotion_engine.py`**
```
class EmotionEngine:
  analyze_async(session_id, transcript: Transcript,
                audio_meta: AudioSignals, turn_no: int) -> None
    # Fire-and-forget
    # asyncio.create_task(_run_analysis(...))

  _run_analysis(session_id, transcript, audio_meta, turn_no) -> None
    # 1. SignalExtractor.extract_lexical_signals(transcript.full_text)
    # 2. SignalExtractor.combine(audio_meta, lexical)
    # 3. EmotionClassifier.classify(combined_signals)
    # 4. Build EmotionSnapshot
    # 5. Persist to emotion_snapshots table
    # 6. Cache in Redis: session:{id}:emotion (HSET)
    # 7. Publish EmotionUpdated event via EventBus
    # 8. Send emotion_update WS event to client (if ENABLE_EMOTION_UI=True)

  get_latest(session_id) -> Optional[EmotionSnapshot]
    # Redis cache read (< 1ms)

  get_session_trend(session_id) -> EmotionTrend
    # Aggregates all snapshots; returns per-emotion trend line
```

### Emotion → Interview Behavior Mapping

| Dominant Emotion | Decision Engine Response |
|---|---|
| NERVOUS | `DifficultyEngine` holds difficulty (no increase); `ConversationStrategy` may offer encouragement |
| CONFIDENT | `DifficultyEngine` threshold_up lowered to 6.5 (level up faster) |
| CONFUSED | `ConversationStrategy` selects OFFER_HINT on next turn |
| FRUSTRATED | `DifficultyEngine` threshold_down raised to 5.0 (level down faster) |
| EXCITED | No change (positive signal) |
| NEUTRAL | Default behavior |

### WebSocket Events Added

| Event | Direction | Payload | Notes |
|---|---|---|---|
| `emotion_update` | S→C | `{ turn_no, dominant, confidence, nervousness, pace_wpm }` | Only sent if `ENABLE_EMOTION_UI=True` |

### Testing Strategy
- Unit: `SignalExtractor` — high filler count transcript → high nervousness signals
- Unit: `SignalExtractor` — fast speech (>200wpm) → high pace signal
- Unit: `EmotionClassifier` — known-nervousness signal set produces nervousness as dominant
- Unit: `EmotionClassifier` — all signals neutral → NEUTRAL dominant
- Unit: Rule weights sum correctly per emotion dimension
- Integration: Full turn → `analyze_async` → EmotionSnapshot in DB within 3s
- Integration: NERVOUS emotion → `DifficultyEngine` holds level (E2E test)

### Acceptance Criteria
- [ ] Emotion analysis never blocks turn loop (completes after TTS starts streaming)
- [ ] EmotionSnapshot persisted within 3s of transcript_final event
- [ ] `get_latest()` reads from Redis cache, not DB (< 5ms)
- [ ] NERVOUS dominant → difficulty level held on next turn (integration test)
- [ ] CONFUSED dominant → OFFER_HINT action returned by FlowController
- [ ] `ENABLE_EMOTION_ENGINE=False` → EmotionEngine skipped entirely, no errors

### Risks
- Rule-based classifier is approximate — not a clinical emotion model; document this clearly in user-facing features
- Audio signals require word timestamps from Whisper (only available with `word_timestamps=True` — adds ~200ms to STT)
- False positives: fast speakers may appear nervous; sensitivity tunable via config

### Estimated Complexity: MEDIUM (3–4 days)

---

---

## Phase 15 — Context Enrichment Layer

### Objective
Build the Context Enricher — a dedicated pre-LLM assembly step that combines all available signals into a single enriched context object. No engine calls LLMProvider directly with ad-hoc parameters anymore; everything flows through the enricher first.

### Deliverables
- `ContextEnricher` class
- `EnrichedContext` DTO
- Fast Path command router (intercepts simple commands before LLM)
- Integration into Orchestrator (replaces direct ContextWindowAssembler calls)

### Files to Create

```
backend/app/
  core/context/
    context_enricher.py
    enriched_context.py       # EnrichedContext DTO
  core/interview/
    fast_path.py              # FastPathRouter

tests/
  unit/
    test_context_enricher.py
    test_fast_path_router.py
  integration/
    test_enriched_context_completeness.py
```

### Classes

**`enriched_context.py`**
```
@dataclass
class EnrichedContext:
  # Identity
  session_id:          str
  user_name:           str
  target_role:         str

  # Document signals
  resume_highlights:   ResumeHighlights
  jd_highlights:       JDHighlights

  # Conversation state
  context_window:      str          # 4-layer assembled string
  turn_count:          int
  covered_topics:      List[str]
  previous_questions:  List[str]    # last 6 question texts (dedup guard)

  # Interview control
  interview_type:      InterviewType
  current_stage:       SessionPhase
  difficulty:          DifficultyLevel
  persona:             PersonaConfig

  # Evaluation signals (latest)
  last_evaluation:     Optional[EvaluationRecord]
  session_eval_avg:    Optional[float]
  strong_dimensions:   List[str]    # dimensions with avg > 7.0
  weak_dimensions:     List[str]    # dimensions with avg < 4.0

  # Emotion signals (latest)
  last_emotion:        Optional[EmotionSnapshot]
  emotion_trend:       Optional[str]   # STABLE | IMPROVING | WORSENING

  # Candidate profile (computed)
  inferred_seniority:  str           # JUNIOR | MID | SENIOR (from resume)
  language:            str

  # Assembly metadata
  assembled_at:        datetime
  total_tokens:        int
```

**`context_enricher.py`**
```
class ContextEnricher:
  # Dependencies: MemoryManager, EvaluationEngine, EmotionEngine,
  #               OrchestratorStateStore, ResumeRepository, JDRepository

  build(session_id: str) -> EnrichedContext
    # Parallel fetch (asyncio.gather):
    #   - MemoryManager.get_primer(session_id)
    #   - MemoryManager.get_recent_turns(session_id, 6)
    #   - EvaluationEngine.get_latest(session_id)
    #   - EvaluationEngine.get_session_aggregate(session_id)
    #   - EmotionEngine.get_latest(session_id)
    #   - EmotionEngine.get_session_trend(session_id)
    #   - OrchestratorStateStore.load(session_id)
    # Assemble ContextWindowAssembler.build(session_id, extra_signals)
    # Compute: strong/weak dimensions, emotion_trend, inferred_seniority
    # Return EnrichedContext

  build_latency_target: 50ms   # all sources from Redis cache
```

**`fast_path.py`**
```
FAST_PATH_PATTERNS = {
  r"\b(repeat|say that again|what was the question)\b":   FastPathCommand.REPEAT,
  r"\b(pause|hold on|wait)\b":                            FastPathCommand.PAUSE,
  r"\b(resume|continue|i'm ready)\b":                    FastPathCommand.RESUME,
  r"\b(next question|skip this|move on)\b":              FastPathCommand.NEXT,
  r"\b(volume up|louder)\b":                             FastPathCommand.VOLUME_UP,
  r"\b(volume down|quieter|too loud)\b":                 FastPathCommand.VOLUME_DOWN,
  r"\b(help|i'm stuck|don't know)\b":                    FastPathCommand.HELP,
  r"\b(replay|play that back|what did i say)\b":         FastPathCommand.REPLAY,
}

@dataclass
class FastPathResult:
  matched:   bool
  command:   Optional[FastPathCommand]
  response:  Optional[str]   # pre-canned TTS text (no LLM needed)

class FastPathRouter:
  check(transcript: str) -> FastPathResult
    # Case-insensitive regex match on transcript
    # Returns FastPathResult(matched=True, command, response) if found
    # Returns FastPathResult(matched=False) if no match

  CANNED_RESPONSES = {
    FastPathCommand.REPEAT:    "Of course. {last_question}",
    FastPathCommand.PAUSE:     "Interview paused. Take your time.",
    FastPathCommand.RESUME:    "Welcome back. Let's continue where we left off.",
    FastPathCommand.NEXT:      "Sure, let's move to the next question.",
    FastPathCommand.HELP:      "That's okay. Think about {topic_hint}. Take your time.",
    FastPathCommand.REPLAY:    "You said: {last_answer_excerpt}",
    FastPathCommand.VOLUME_UP: "I'll speak a bit louder.",
    FastPathCommand.VOLUME_DOWN: "I'll speak a bit quieter.",
  }
```

### Updated Orchestrator Turn Flow
```
on_user_answer(session_id, transcript):
  1. FastPathRouter.check(transcript.full_text)
     → IF matched:
         handle command immediately
         skip steps 2–8
         return canned TTS response
     → IF not matched: continue

  2. EnrichedContext = ContextEnricher.build(session_id)   # parallel fetches
  3. DecisionContext built from EnrichedContext
  4. DecisionResult = InterviewFlowController.decide(ctx)
  5. PromptBuilder.build(request using EnrichedContext + DecisionResult)
  6. LLMProvider.stream_generate(prompt)
  7. TTSProvider.stream_synthesize(llm_stream)
  8. [async] EvaluationEngine.evaluate_async(...)
  9. [async] EmotionEngine.analyze_async(...)
  10. [async] AnalyticsEngine.record_turn(...)
  11. EventBus.publish(TurnCompleted)
  12. yield TTS audio chunks
```

### WebSocket Events Added

| Event | Direction | Payload |
|---|---|---|
| `fast_path_ack` | S→C | `{ command: str, response_text: str }` |

### Testing Strategy
- Unit: `FastPathRouter` — each pattern matched case-insensitively
- Unit: `FastPathRouter` — non-command speech returns `matched=False`
- Unit: `ContextEnricher.build()` — all fields populated from mocked sources
- Unit: `EnrichedContext` — `strong_dimensions` correct for given eval averages
- Integration: Fast path `"repeat"` → canned TTS, no LLM call made
- Integration: `build()` completes in < 50ms when all data in Redis

### Acceptance Criteria
- [ ] `"repeat that please"` → FastPathCommand.REPEAT, no LLM invoked
- [ ] `"i'm ready to continue"` → FastPathCommand.RESUME, session resumed
- [ ] Unrecognized speech → `matched=False`, normal LLM flow continues
- [ ] `ContextEnricher.build()` < 50ms (all Redis, parallel fetch)
- [ ] `EnrichedContext` contains non-null emotion and evaluation for turn ≥ 2
- [ ] `ENABLE_FAST_PATH=False` → FastPathRouter always returns `matched=False`

### Risks
- Fast path false positives (e.g., candidate says "I think we should pause here" in answer) — match on full phrase, not single words; add confidence threshold

### Estimated Complexity: MEDIUM (3 days)

---

## Phase 16 — Text-to-Speech (Edge TTS)

### Objective
Implement the TTS adapter and wire real audio output into the Orchestrator. Replaces the silent audio stub from Phase 11. Adds streaming synthesis so the first audio chunk arrives before the full LLM response is generated.

### Deliverables
- `TTSProvider` port implementation (Edge TTS)
- Streaming synthesis (token-by-token sentence buffering)
- Voice selection per persona
- Audio format normalization (MP3 chunks for WS delivery)
- TTS factory

### Files to Create

```
backend/app/
  adapters/tts/
    edge_tts_adapter.py
    tts_factory.py
  core/
    audio/
      tts_streamer.py         # Sentence buffer + streaming coordinator

tests/
  unit/
    test_tts_streamer.py
  integration/
    test_edge_tts_adapter.py  # Requires network (edge-tts library)
```

### Classes

**`edge_tts_adapter.py`**
```
class EdgeTTSAdapter(TTSProvider):
  # Uses edge-tts Python library (Microsoft Edge TTS, free, no API key)
  # Voices selected per persona via voice_id field

  synthesize(text: str, voice_id: str) -> bytes
    # Full synthesis; returns complete MP3 bytes
    # Used for pre-warming opening question

  stream_synthesize(text_stream: AsyncIterator[str],
                    voice_id: str) -> AsyncIterator[bytes]
    # Token stream in → audio chunk stream out
    # Buffers tokens until sentence boundary detected
    # Synthesizes sentence; yields MP3 chunks immediately
    # Enables first audio before full LLM response complete

  get_available_voices() -> List[VoiceInfo]
  supports_streaming() -> bool: return True
```

**`tts_streamer.py`**
```
class TTSStreamer:
  # Bridges LLM token stream to TTS synthesis
  # Key: don't wait for full LLM response — synthesize sentence by sentence

  SENTENCE_BOUNDARIES = {'.', '!', '?', '\n'}
  MIN_SENTENCE_TOKENS = 8     # avoid synthesizing tiny fragments

  stream(llm_token_stream: AsyncIterator[str],
         tts: TTSProvider,
         voice_id: str) -> AsyncIterator[bytes]
    # Buffer tokens
    # When sentence boundary detected AND buffer >= MIN_SENTENCE_TOKENS:
    #   synthesize buffered text → yield audio chunks
    #   clear buffer
    # On stream end: synthesize remaining buffer

  collect_full_text(token_stream: AsyncIterator[str]) -> tuple[str, AsyncIterator[bytes]]
    # Returns (full_text, audio_chunk_stream) simultaneously
    # full_text available after stream ends (for memory storage)
    # audio_chunk_stream available immediately (for WS delivery)
```

### WS Audio Delivery (completing Phase 4 stub)
```
# audio_ws.py — outbound audio delivery
async def stream_tts_to_client(session_id, audio_stream):
  seq = 0
  async for chunk in audio_stream:
    await connection_manager.send_binary(
      session_id,
      build_audio_frame(seq, chunk, is_last=False)
    )
    await connection_manager.send_event(
      session_id, "audio_chunk",
      { "seq": seq, "format": "mp3" }
    )
    seq += 1
  await connection_manager.send_event(
    session_id, "audio_end", { "seq_total": seq }
  )
```

### Persona Voice Mapping
```
PERSONA_VOICES = {
  "default":          "en-US-AriaNeural",        # Female, warm
  "senior_engineer":  "en-US-GuyNeural",         # Male, confident
  "hr_manager":       "en-US-JennyNeural",       # Female, professional
  "eng_manager":      "en-US-DavisNeural",       # Male, authoritative
  "behavioral":       "en-US-SaraNeural",        # Female, empathetic
}
```

### Testing Strategy
- Unit: `TTSStreamer` — sentence boundary detection (periods, exclamation, question marks)
- Unit: `TTSStreamer` — short fragments buffered until MIN_SENTENCE_TOKENS met
- Integration: `EdgeTTSAdapter.synthesize()` produces valid MP3 bytes (real network call)
- Integration: `stream_synthesize()` yields first audio chunk before full text completed
- Integration: First audio chunk received within 1.5s of LLM first token (E2E)

### Acceptance Criteria
- [ ] First TTS audio chunk arrives at client within 1.5s of `thinking` event
- [ ] Full question spoken within 4s for a typical 2-sentence question
- [ ] Persona voice changes when `persona_id` changed (verified by voice_id in request)
- [ ] `TTS_PROVIDER=edge_tts` loads EdgeTTSAdapter; future provider swappable
- [ ] Synthesized audio plays correctly in Flutter `just_audio` player
- [ ] Silent audio stub from Phase 11 fully replaced — no empty audio events

### Risks
- Edge TTS requires network access — offline environments need fallback (document clearly)
- Rate limiting: Edge TTS is a free service — test under load; self-hosted TTS server as enterprise option

### Estimated Complexity: MEDIUM (3 days)

---

## Phase 17 — Frontend Integration

### Objective
Build the complete Flutter interview experience: session setup, real-time voice conversation UI, transcript display, and report viewer. This phase wires the Flutter client to every backend system built in Phases 1–16.

### Deliverables
- Auth screens (login, register, forgot password)
- Resume and JD upload flow
- Interview setup page (type, difficulty, persona, resume, JD selection)
- Live interview session page (avatar, waveform, transcript, controls)
- Post-interview report page
- History list page
- Full WebSocket lifecycle management (connect, reconnect, graceful close)
- Audio capture → binary WS send
- Audio playback for TTS chunks

### Files to Create

```
frontend/lib/
  features/
    auth/
      data/datasources/auth_remote_datasource.dart
      data/models/auth_response_model.dart
      data/repositories/auth_repository_impl.dart
      domain/entities/user.dart
      domain/repositories/auth_repository.dart
      domain/usecases/login_usecase.dart
      domain/usecases/register_usecase.dart
      domain/usecases/logout_usecase.dart
      presentation/bloc/auth_bloc.dart
      presentation/pages/login_page.dart
      presentation/pages/register_page.dart
      presentation/widgets/auth_form_widget.dart

    resume/
      data/datasources/resume_remote_datasource.dart
      data/models/resume_model.dart
      domain/usecases/upload_resume_usecase.dart
      domain/usecases/poll_parse_status_usecase.dart
      presentation/bloc/resume_bloc.dart
      presentation/pages/resume_upload_page.dart
      presentation/widgets/parse_progress_widget.dart

    interview/
      data/datasources/
        interview_remote_datasource.dart  # REST calls
        interview_ws_datasource.dart      # WS event subscription
      data/models/
        session_model.dart
        question_model.dart
        ws_event_model.dart
      domain/entities/
        interview_session.dart
        conversation_turn.dart
      domain/usecases/
        create_session_usecase.dart
        start_session_usecase.dart
        end_session_usecase.dart
      presentation/bloc/
        interview_setup_bloc.dart
        interview_session_bloc.dart
        interview_session_state.dart
        interview_session_event.dart
      presentation/pages/
        interview_setup_page.dart
        interview_session_page.dart
        interview_report_page.dart
      presentation/widgets/
        interviewer_avatar_widget.dart    # animated, SPEAKING/LISTENING states
        voice_waveform_widget.dart        # real-time amplitude bars
        transcript_overlay_widget.dart    # rolling Q&A display
        user_turn_card.dart
        ai_turn_card.dart
        control_bar_widget.dart           # mute, pause, end buttons
        session_timer_widget.dart
        emotion_indicator_widget.dart     # optional: shows dominant emotion

    history/
      data/ domain/ presentation/        # list of past sessions
    report/
      data/ domain/ presentation/        # detailed report view

  core/
    network/
      api_client.dart                    # Dio, auth interceptor, retry
      ws_client.dart                     # WS lifecycle (connect/disconnect/reconnect)
      ws_event_router.dart               # routes incoming events to BLoC
    audio/
      audio_capture_service.dart         # record package wrapper
      audio_player_service.dart          # just_audio TTS playback
      audio_frame_builder.dart           # builds binary frames with header
```

### Key BLoC: `InterviewSessionBloc`

```dart
// Events
abstract class InterviewSessionEvent {}
class SessionStartRequested extends InterviewSessionEvent {}
class AudioChunkReceived extends InterviewSessionEvent { Uint8List chunk; }
class WsEventReceived extends InterviewSessionEvent { WsEventModel event; }
class PauseRequested extends InterviewSessionEvent {}
class ResumeRequested extends InterviewSessionEvent {}
class EndRequested extends InterviewSessionEvent {}

// States
abstract class InterviewSessionState {}
class SessionIdle extends InterviewSessionState {}
class SessionConnecting extends InterviewSessionState {}
class SessionReady extends InterviewSessionState {}
class InterviewerSpeaking extends InterviewSessionState {
  List<int> audioBuffer; int currentQuestionNo; String questionText;
}
class UserSpeaking extends InterviewSessionState {
  double amplitude; String partialTranscript;
}
class Processing extends InterviewSessionState {}
class SessionPaused extends InterviewSessionState {}
class SessionCompleting extends InterviewSessionState {}
class SessionCompleted extends InterviewSessionState { String reportId; }
class SessionError extends InterviewSessionState { String message; bool recoverable; }
```

### WebSocket Client State Machine (Flutter)

```dart
// ws_client.dart reconnect logic
class WsClient {
  connect(sessionId, wsToken) -> Stream<WsEventModel>
  disconnect() -> void
  sendEvent(event, payload) -> void
  sendBinary(Uint8List data) -> void
  reconnect() -> Future<void>
    // 1. Request new WS token: POST /interviews/{id}/ws-token
    // 2. Re-open WebSocket with new token
    // 3. Send session_ready to resume
    // 4. Notify BLoC: reconnected
}
```

### Audio Playback Integration
```dart
// audio_player_service.dart
// Receives base64-encoded MP3 chunks from WS audio_chunk events
// Queues chunks in StreamController<Uint8List>
// just_audio StreamAudioSource consumes the stream
// Result: TTS plays as chunks arrive (true streaming playback)
```

### Interview Setup Page — Fields
```
interview_type:   [HR, Technical, Behavioral, Mixed]
difficulty:       [Easy, Medium, Hard, Adaptive]
persona:          [Default, Senior Engineer, HR Manager, Eng Manager]
resume:           [dropdown of uploaded resumes | upload new]
job_description:  [dropdown of saved JDs | paste new | skip]
max_questions:    [slider: 5–20, default 12]
language:         [English (default), future: others]
```

### Testing Strategy
- Widget tests: Auth forms validate email/password correctly
- Widget tests: `InterviewSessionBloc` state transitions verified
- Widget tests: `TranscriptOverlayWidget` renders user and AI turns correctly
- Integration: Full login → setup → session start → 1 turn → end (golden test)
- Integration: WS disconnect → reconnect within 60s → session resumes
- Integration: Audio chunks → waveform widget updates amplitude

### Acceptance Criteria
- [ ] Login → token stored securely in `flutter_secure_storage`
- [ ] Resume upload → parse status polling → "Ready" indicator within 30s
- [ ] Interview starts within 2s of "Start Interview" tap
- [ ] Waveform animates in real-time while user speaks
- [ ] Transcript overlay shows partial STT results live (< 500ms lag)
- [ ] TTS audio plays within 1.5s of server `thinking` event
- [ ] Network disconnect → reconnect banner shown → session auto-resumes
- [ ] Report page renders overall score, radar chart, improvement plan

### Risks
- iOS/Android mic permission handling differs — test on both platforms
- `just_audio` streaming: ensure buffer management prevents gaps in playback
- `go_router` redirect loops on auth state changes — guard routes carefully

### Estimated Complexity: VERY HIGH (8–10 days)

---

## Phase 18 — Interview Analytics Engine

### Objective
Build the Analytics Engine that computes session-level speech and coverage metrics. Analytics run asynchronously after session completion and feed the report, history stats API, and future admin dashboards.

### Deliverables
- `AnalyticsEngine` class
- Per-turn running counters (updated after every turn)
- Session aggregate computation (runs on session end)
- `session_analytics` table population (already migrated in Phase 3)
- Analytics API endpoints
- History stats endpoint

### Files to Create

```
backend/app/
  core/interview/
    analytics_engine.py
  infrastructure/repositories/
    analytics_repository.py   # (already scaffolded in Phase 3)
  api/v1/routers/
    history.py                # Paginated history + stats endpoint

tests/
  unit/
    test_analytics_engine.py
  integration/
    test_analytics_end_to_end.py
```

### Classes

**`analytics_engine.py`**
```
class AnalyticsEngine:
  record_turn(session_id, turn_meta: TurnMeta) -> None
    # Called after every turn (fire-and-forget)
    # Increments Redis running counters:
    #   session:{id}:analytics HINCRBY user_speaking_secs, ai_speaking_secs
    #   HINCRBY filler_word_count, total_words, unique_words
    #   LPUSH speaking_speeds wpm_value

  compute_session_analytics(session_id) -> SessionAnalytics
    # Called after InterviewCompleted event
    # Reads all answers + emotion snapshots + evaluation records from DB
    # Computes all metrics (see below)
    # Persists to session_analytics table
    # Returns SessionAnalytics object

  get_session_analytics(session_id) -> Optional[SessionAnalytics]
    # Used by report and history APIs

  get_user_aggregate_stats(user_id) -> UserAggregateStats
    # Across all sessions: avg_score, count, trend, improvement
```

### Metrics Computed

```
Per-Session Metrics:
  avg_answer_length_words:   mean word count per answer
  total_user_speaking_secs:  sum of all answer durations
  total_ai_speaking_secs:    sum of all question durations (from TTS metadata)
  total_silence_secs:        session_duration - user_speaking - ai_speaking
  filler_word_count:         sum from EmotionEngine lexical signals per turn
  filler_words_detected:     { "um": 12, "uh": 7, "like": 5 }
  vocabulary_richness:       len(unique_words_all_turns) / len(all_words)
  avg_speaking_speed_wpm:    mean speaking pace across all turns
  question_coverage_pct:     questions_asked / max_questions * 100
  topic_coverage:            { topic: { asked: N, planned: M } }
  difficulty_progression:    [ { turn: 1, difficulty: "EASY" }, ... ]

User Aggregate Stats (across all sessions):
  total_sessions:            int
  avg_overall_score:         float
  score_trend:               List[float]   # last 10 session scores
  most_improved_dimension:   str
  weakest_dimension:         str
  total_practice_hours:      float
```

### New API Endpoints

```
GET /api/v1/history
  Query params: page, page_size, interview_type, status
  Response: { sessions: List[SessionSummary], total, page, page_size }

GET /api/v1/history/stats
  Response: UserAggregateStats

DELETE /api/v1/history/{session_id}
  Soft-deletes session from user's history view

GET /api/v1/interviews/{id}/analytics
  Response: SessionAnalytics (after session COMPLETED)
```

### `SessionSummary` DTO
```
SessionSummary:
  session_id, interview_type, difficulty, persona_id,
  status, started_at, duration_secs,
  overall_score, question_coverage_pct,
  dominant_emotion, avg_speaking_speed_wpm,
  report_id (if available)
```

### Testing Strategy
- Unit: `compute_session_analytics` — all metric formulas verified with known inputs
- Unit: `vocabulary_richness` — 100% unique words → 1.0; all same word → near 0
- Unit: Running counter increments correctly per turn
- Integration: Session with 5 turns → `compute_session_analytics` → all fields populated
- Integration: `GET /history/stats` returns correct aggregate across 3 test sessions

### Acceptance Criteria
- [ ] `session_analytics` table populated within 30s of session COMPLETED
- [ ] `total_user_speaking_secs` matches sum of answer `duration_secs` (±1s)
- [ ] `filler_words_detected` JSON populated from EmotionEngine lexical signals
- [ ] `GET /history` returns sessions in descending `started_at` order
- [ ] `GET /history/stats` returns `score_trend` as list of last 10 session scores
- [ ] Analytics computation does not block session completion flow

### Estimated Complexity: MEDIUM (3 days)

---

## Phase 19 — Feedback Engine & Reports

### Objective
Build the post-interview report generation system: Feedback Engine synthesizes a full narrative report, PDF is generated, and report endpoints are exposed. This is the final deliverable visible to users after an interview.

### Deliverables
- `FeedbackEngine` class (full implementation — replaces Phase 11 stub)
- PDF report generator
- Report REST endpoints
- Report delivery (WS event + email notification stub)

### Files to Create

```
backend/app/
  core/interview/
    feedback_engine.py
  core/reporting/
    pdf_generator.py          # WeasyPrint-based PDF generation
    report_builder.py         # Assembles SessionReportData DTO
  workers/
    report_worker.py          # Background: FeedbackEngine + PDF generation
  api/v1/routers/
    reports.py

tests/
  unit/
    test_feedback_engine.py
    test_report_builder.py
  integration/
    test_report_generation_e2e.py
    test_pdf_generation.py
```

### Classes

**`feedback_engine.py`**
```
class FeedbackEngine:
  generate_report_async(session_id) -> None
    # Fire-and-forget from Orchestrator on session end
    # asyncio.create_task(_run_report(...))

  _run_report(session_id) -> None
    # 1. ReportBuilder.assemble(session_id) → SessionReportData
    # 2. Build report prompt from generate_report.j2
    # 3. LLMProvider.structured_generate(prompt, REPORT_SCHEMA)
    # 4. Validate + parse response
    # 5. Persist Report + FeedbackItems to DB
    # 6. Trigger PDFGenerator.generate_async(report_id)
    # 7. Publish FeedbackGenerated event
    # 8. ConnectionManager: send report_ready WS event (if client connected)
    #    OR: email_service.send_report_ready_email (if client offline)
    # 9. Update session status → COMPLETED
```

**`report_builder.py`**
```
@dataclass
class SessionReportData:
  session:        InterviewSession
  questions:      List[Question]
  answers:        List[Answer]
  evaluations:    List[EvaluationRecord]
  emotion_trend:  List[EmotionSnapshot]
  analytics:      SessionAnalytics
  session_agg:    EvaluationAggregate
  resume_summary: str
  jd_summary:     str

class ReportBuilder:
  assemble(session_id) -> SessionReportData
    # Fetches all data in parallel from DB
    # Verifies all evaluations present (wait up to 10s if pending)
```

**`pdf_generator.py`**
```
class PDFGenerator:
  generate_async(report_id) -> None
    # asyncio.create_task(_generate(report_id))

  _generate(report_id) -> None
    # 1. Load Report + FeedbackItems from DB
    # 2. Load analytics, evaluations for session
    # 3. Render Jinja2 HTML template: templates/report.html
    # 4. WeasyPrint.HTML(string=html).write_pdf() → bytes
    # 5. StorageProvider.save(bytes, path=reports/{user_id}/{report_id}.pdf)
    # 6. Update report.pdf_url in DB
```

### Report JSON Schema (for `structured_generate`)
```json
{
  "type": "object",
  "required": ["overall_score","summary","strengths","weaknesses",
               "improvement_plan","feedback_items"],
  "properties": {
    "overall_score": { "type": "number", "minimum": 0, "maximum": 10 },
    "summary": { "type": "string", "maxLength": 800 },
    "strengths": {
      "type": "array", "items": { "type": "string" }, "maxItems": 6
    },
    "weaknesses": {
      "type": "array", "items": { "type": "string" }, "maxItems": 6
    },
    "improvement_plan": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "area": { "type": "string" },
          "suggestion": { "type": "string" },
          "resources": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "feedback_items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "dimension": { "type": "string" },
          "score": { "type": "number" },
          "feedback": { "type": "string" },
          "examples": { "type": "array", "items": { "type": "string" } },
          "priority": { "enum": ["HIGH","MEDIUM","LOW"] }
        }
      }
    }
  }
}
```

### Report API Endpoints

```
GET  /api/v1/interviews/{id}/report    get full report
GET  /api/v1/reports                   list all reports (paginated)
GET  /api/v1/reports/{id}/pdf          download PDF (pre-signed S3 URL)
```

### PDF Template Structure
```
templates/report.html  (Jinja2 + CSS)
  Page 1: Header + Overall Score gauge + Radar chart (8 dimensions)
           3-paragraph narrative summary
  Page 2: Question-by-question breakdown
           Each: question text, answer excerpt, evaluation scores table, inline feedback
  Page 3: Strengths (bulleted) + Improvement Plan (prioritized)
           Resources list per area
  Page 4: Session Analytics summary
           Speaking stats, filler words, topic coverage bar chart
  Page 5: Full verbatim transcript with timestamps
```

### Testing Strategy
- Unit: `ReportBuilder.assemble()` — all fields populated from mocked repos
- Unit: Report JSON schema validation — missing `overall_score` rejected
- Integration: Session end → report generated → `report_ready` WS event within 15s
- Integration: PDF file produced, uploaded to S3/MinIO, `pdf_url` set in DB
- Integration: `GET /reports/{id}/pdf` returns valid pre-signed URL

### Acceptance Criteria
- [ ] Report generated within 15s of session COMPLETING
- [ ] PDF produced with correct candidate name, date, scores
- [ ] `report_ready` WS event sent if client still connected
- [ ] `GET /interviews/{id}/report` returns 404 if report not yet generated, 200 once ready
- [ ] Report `overall_score` = weighted mean of all 8 evaluation dimensions
- [ ] `improvement_plan` contains at least 1 item for sessions with avg score < 6.0

### Risks
- WeasyPrint requires system libraries (libpango, libcairo) — add to Dockerfile
- PDF generation can take 3–5s for long sessions — run in separate worker process

### Estimated Complexity: HIGH (4–5 days)

---

---

## Phase 20 — Deployment & Production Hardening

### Objective
Containerize every service, build the CI/CD pipeline, configure production infrastructure, add health checks, set up observability, and validate the full system under load. This phase takes the working dev system to a production-ready deployment.

### Deliverables
- Production Dockerfiles for all services
- Docker Compose (dev) and Kubernetes manifests (prod)
- GitHub Actions CI/CD pipeline
- Nginx configuration (reverse proxy + WS upgrade)
- Environment secrets management
- OpenTelemetry instrumentation across all services
- Grafana dashboards (latency, sessions, errors)
- Sentry error tracking integration
- Load test suite (Locust)
- Runbook documentation

### Files to Create

```
backend/
  Dockerfile                      # Multi-stage: builder + runtime
  Dockerfile.stt_worker           # GPU-enabled STT worker image
  Dockerfile.report_worker        # Report + PDF generation worker

infra/
  docker-compose.yml              # Full dev stack (all services)
  docker-compose.prod.yml         # Prod overrides (no volume mounts)
  nginx/
    nginx.conf                    # Reverse proxy, WS upgrade, SSL termination
    ssl/                          # Certs (Let's Encrypt / ACM)
  k8s/
    namespace.yaml
    secrets.yaml                  # External Secrets Operator template
    api-deployment.yaml           # REST service (2-4 replicas)
    ws-deployment.yaml            # WS service (2-4 replicas, sticky sessions)
    stt-deployment.yaml           # STT worker (1-2 GPU replicas)
    report-deployment.yaml        # Report worker (1-2 replicas)
    postgres-statefulset.yaml     # Or reference to RDS
    redis-deployment.yaml         # Or reference to ElastiCache
    hpa.yaml                      # HorizontalPodAutoscaler for API + WS
    ingress.yaml                  # nginx ingress controller
  terraform/
    main.tf                       # AWS/GCP infra as code
    rds.tf
    elasticache.tf
    s3.tf
    ecs_or_eks.tf

.github/workflows/
  ci.yml                          # Test + lint on every PR
  cd.yml                          # Build + deploy on merge to main
  security.yml                    # bandit + trivy on every push

scripts/
  smoke_test.py                   # Post-deploy health check script
  load_test/
    locustfile.py                 # Load test scenarios
  runbooks/
    incident_response.md
    rollback_procedure.md
    scaling_guide.md

backend/app/
  shared/
    telemetry/
      otel_setup.py               # OpenTelemetry tracer + meter setup
      middleware.py               # Request tracing middleware
  api/v1/routers/
    health.py                     # /health, /health/live, /health/ready
```

### Dockerfile (Multi-Stage)

```dockerfile
# Conceptual — not production code

# Stage 1: Builder
FROM python:3.12-slim AS builder
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir build && pip install --no-cache-dir .

# Stage 2: Runtime
FROM python:3.12-slim AS runtime
RUN adduser --disabled-password --gecos "" appuser
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=builder /usr/local/bin /usr/local/bin
COPY app/ app/
COPY config/ config/
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000",
     "--workers", "2", "--loop", "uvloop"]
```

### CI/CD Pipeline (GitHub Actions)

```yaml
# .github/workflows/cd.yml  (conceptual)
on:
  push:
    branches: [main]

jobs:
  test:
    - pytest --cov=app --cov-report=xml
    - flutter test

  security:
    - bandit -r app/ -ll
    - trivy image $IMAGE

  build:
    - docker build -t $REGISTRY/api:$SHA .
    - docker push $REGISTRY/api:$SHA

  deploy-staging:
    - helm upgrade --install ai-interview ./infra/helm --set image.tag=$SHA
    - python scripts/smoke_test.py --env staging

  approve:
    - environment: production
    - required_reviewers: [tech-lead]

  deploy-production:
    - helm upgrade --install ai-interview ./infra/helm
        --set image.tag=$SHA --set env=production
    - python scripts/smoke_test.py --env production
    - rollback on health check failure
```

### Observability Stack

**OpenTelemetry Instrumentation:**
```python
# shared/telemetry/otel_setup.py  (conceptual)
# Instruments: FastAPI, SQLAlchemy, Redis, httpx, asyncio
# Exports to: OTLP endpoint (Grafana Tempo or Jaeger)
# Auto-instruments: DB queries, HTTP calls, WS events
# Manual spans: LLM calls, STT calls, TTS calls (critical path)
```

**Grafana Dashboards:**
```
Dashboard 1: System Overview
  - Active sessions (Gauge)
  - Sessions/hour (Time series)
  - Error rate (Time series)
  - P50/P95/P99 turn latency (Histogram)

Dashboard 2: Voice Pipeline
  - VAD processing time
  - STT latency (P50/P95)
  - TTS first chunk latency
  - Audio buffer queue depth

Dashboard 3: LLM Performance
  - LLM first token latency per provider
  - LLM retry rate
  - Circuit breaker state
  - Token usage per session

Dashboard 4: Business Metrics
  - Sessions completed vs abandoned
  - Avg score per interview type
  - Report generation success rate
  - Top error codes
```

**Key Alerts:**
```
CRITICAL: sessions_active > 450 (90% capacity) → scale up trigger
CRITICAL: LLM circuit breaker OPEN → PagerDuty
CRITICAL: DB connection pool > 90% → investigate
ERROR: STT worker queue depth > 50 → add STT workers
ERROR: turn_total_ms P95 > 5000ms → latency regression
WARNING: llm_fallback_total rate > 5/min → LLM degraded
```

### Load Test Scenarios (Locust)

```python
# scripts/load_test/locustfile.py  (conceptual)
class InterviewUserBehavior(HttpUser):
  @task
  def full_interview_session(self):
    # 1. Register / login
    # 2. Create session
    # 3. Open WS connection
    # 4. Send session_ready
    # 5. Simulate 5 turns: send 10s of PCM16 audio, receive transcript + TTS
    # 6. End session
    # Measure: turn latency, WS stability, report generation time

# Target load: 100 concurrent users
# Ramp: 10 users/minute
# Duration: 30 minutes
# Success criteria:
#   - P95 turn latency < 4s
#   - Error rate < 0.5%
#   - 0 WS disconnections due to server error
```

### Health Check Endpoints

```
GET /health
  Response: { status: "ok"|"degraded", version, uptime_s, checks: {...} }

GET /health/live
  Response: 200 OK  (k8s liveness — process running)

GET /health/ready
  Response: 200 if DB + Redis reachable; 503 if not
  Used by k8s readiness probe to remove pod from LB during startup

GET /health/detailed  (internal only, not exposed externally)
  Response: {
    database: "ok" | "error",
    redis: "ok" | "error",
    llm_circuit_breaker: "CLOSED" | "OPEN" | "HALF_OPEN",
    stt_worker_queue_depth: int,
    active_sessions: int,
    version: str
  }
```

### Production Hardening Checklist

**Security:**
- [ ] All secrets in AWS Secrets Manager or Vault (no env file in prod)
- [ ] S3 bucket ACL: private (no public access)
- [ ] Redis TLS enabled, auth required
- [ ] DB connection via SSL only
- [ ] CORS restricted to production domains only
- [ ] Rate limiting active on all public endpoints
- [ ] Sentry DSN configured, PII scrubbing enabled

**Reliability:**
- [ ] DB read replica configured for report/history queries
- [ ] PgBouncer pooler deployed
- [ ] Redis Sentinel or Cluster for HA
- [ ] STT worker graceful shutdown (finish in-flight transcriptions)
- [ ] WS service sticky sessions enabled on LB
- [ ] HPA configured: CPU > 70% → scale up API/WS pods

**Operations:**
- [ ] Alembic migrations run via init container before pods start
- [ ] `seed_questions.py` run once on first deploy
- [ ] Log level configurable without redeploy (env var)
- [ ] Rollback procedure documented and tested
- [ ] On-call runbook reviewed by all engineers

### Acceptance Criteria
- [ ] `docker compose up` starts entire system in < 60s
- [ ] CI pipeline runs in < 10 minutes
- [ ] Deploy to staging in < 5 minutes (rolling update, zero downtime)
- [ ] `smoke_test.py` passes on staging and production post-deploy
- [ ] Load test: 100 concurrent sessions, P95 turn latency < 4s, error rate < 0.5%
- [ ] Grafana dashboards show all 4 dashboard panels with live data
- [ ] PagerDuty fires within 2 min of LLM circuit breaker opening
- [ ] Pod restart recovers cleanly (no session state lost, Redis in sync)

### Risks
- GPU node availability in cloud — provision reserved instances; have CPU fallback plan
- Cold start latency (Whisper model load, LLM first request) — pre-warm strategy required
- Database migration failures on deploy — always test migration on staging DB first

### Estimated Complexity: HIGH (5–6 days)

---

---

## Appendix A — Complete Dependency Graph

### Module → Module Dependencies

```
Phase 0  (Environment)
  └─► Phase 1  (Scaffold)

Phase 1  (Scaffold)
  └─► Phase 2  (Auth)
  └─► Phase 3  (Database)
  └─► Phase 4  (WebSocket Infra)

Phase 2  (Auth)
  └─► Phase 3  (Database — user/refresh_token tables)
  └─► Phase 11 (Orchestrator — get_current_user dependency)
  └─► Phase 17 (Frontend — login/register screens)

Phase 3  (Database)
  └─► Phase 11 (Orchestrator — all repositories)
  └─► Phase 13 (Evaluation Engine — evaluation_repository)
  └─► Phase 14 (Emotion Engine — emotion_repository)
  └─► Phase 18 (Analytics — analytics_repository)
  └─► Phase 19 (Feedback/Reports — report_repository)

Phase 4  (WebSocket Infra)
  └─► Phase 5  (Voice Streaming — audio_ws uses ConnectionManager)
  └─► Phase 11 (Orchestrator — sends events via ConnectionManager)
  └─► Phase 16 (TTS — streams audio via ConnectionManager)

Phase 5  (Voice Streaming)
  └─► Phase 6  (VAD — consumes AudioFrames)

Phase 6  (VAD)
  └─► Phase 7  (STT — consumes SpeechSegments)

Phase 7  (STT)
  └─► Phase 11 (Orchestrator — delivers Transcript)
  └─► Phase 14 (Emotion Engine — word timestamps)
  └─► Phase 18 (Analytics — speaking pace)

Phase 8  (Conversation Memory)
  └─► Phase 9  (LLM — summary compression)
  └─► Phase 11 (Orchestrator — MemoryManager used in every turn)
  └─► Phase 15 (Context Enricher — ContextWindowAssembler)

Phase 9  (LLM Provider)
  └─► Phase 10 (Prompt Builder — LLMProvider injected)
  └─► Phase 11 (Orchestrator — LLMProvider injected)
  └─► Phase 13 (Evaluation Engine — LLMProvider injected)
  └─► Phase 14 (Emotion Engine — optional LLM path)
  └─► Phase 19 (Feedback Engine — LLMProvider injected)

Phase 10 (Prompt Builder)
  └─► Phase 11 (Orchestrator — PromptBuilder injected)

Phase 11 (Orchestrator)
  └─► Phase 12 (Decision Engine — replaces stub)
  └─► Phase 13 (Evaluation Engine — wired async)
  └─► Phase 14 (Emotion Engine — wired async)
  └─► Phase 15 (Context Enricher — replaces direct assembly)
  └─► Phase 16 (TTS — stream_synthesize called in turn loop)
  └─► Phase 17 (Frontend — consumes all WS events)
  └─► Phase 18 (Analytics — record_turn called async)
  └─► Phase 19 (Feedback Engine — triggered on session end)

Phase 12 (Decision Engine)
  └─► Phase 11 (Orchestrator — replaces stub DecisionEngine)
  └─► Phase 13 (consumes EvaluationRecord from cache)
  └─► Phase 14 (consumes EmotionSnapshot from cache)

Phase 13 (Evaluation Engine)
  └─► Phase 12 (provides last_eval to DecisionContext)
  └─► Phase 19 (provides evaluation data for report)

Phase 14 (Emotion Engine)
  └─► Phase 12 (provides last_emotion to DecisionContext)
  └─► Phase 18 (provides filler word counts to analytics)
  └─► Phase 19 (provides emotion_trend for report)

Phase 15 (Context Enricher)
  └─► Phase 11 (Orchestrator — EnrichedContext replaces raw params)

Phase 16 (TTS)
  └─► Phase 11 (Orchestrator — audio streamed in turn loop)
  └─► Phase 17 (Frontend — plays audio chunks)

Phase 17 (Frontend)
  └─► All phases (consumes APIs and WS events from all backend phases)

Phase 18 (Analytics)
  └─► Phase 19 (SessionAnalytics included in report)

Phase 19 (Feedback/Reports)
  └─► Phase 17 (Frontend — report page renders data)

Phase 20 (Deployment)
  └─► All phases (packages and deploys everything)
```

---

## Appendix B — Module Dependency Order (Build Sequence)

The correct sequential order respecting all dependencies:

```
TIER 0 — Foundation (can be done in parallel by different engineers)
  Phase 0  Development Environment
  Phase 1  Project Scaffold

TIER 1 — Infrastructure (parallel tracks)
  Track A: Phase 2 → Phase 3
  Track B: Phase 4

TIER 2 — Voice Pipeline (sequential)
  Phase 5 → Phase 6 → Phase 7

TIER 3 — Intelligence Foundation (parallel tracks)
  Track A: Phase 8 → Phase 9 → Phase 10
  Track B: (waits for Phase 7 to complete)

TIER 4 — Core Engine (sequential, depends on Tier 2+3)
  Phase 11 (Orchestrator — stub Decision Engine)
  Phase 12 (Decision Engine — full, replaces stub)

TIER 5 — Signal Engines (parallel, depend on Phase 11)
  Track A: Phase 13 (Evaluation Engine)
  Track B: Phase 14 (Emotion Engine)

TIER 6 — Integration Layer (sequential)
  Phase 15 (Context Enricher — depends on 13+14)

TIER 7 — Output Layer (parallel)
  Track A: Phase 16 (TTS)
  Track B: Phase 17 (Frontend — can start with auth/setup pages in parallel)

TIER 8 — Post-Interview (parallel)
  Track A: Phase 18 (Analytics)
  Track B: Phase 19 (Feedback + Reports)

TIER 9 — Production
  Phase 20 (Deployment)
```

---

## Appendix C — Critical Path

The critical path is the longest sequential chain that determines the minimum project duration. No parallel work can shorten it.

```
Phase 0 (2d)
  → Phase 1 (2d)
    → Phase 2 (4d)
      → Phase 3 (4d)
        → Phase 4 (5d)
          → Phase 5 (4d)
            → Phase 6 (4d)
              → Phase 7 (5d)
                → Phase 8 (4d)
                  → Phase 9 (5d)
                    → Phase 10 (3d)
                      → Phase 11 (8d)   ← longest single phase
                        → Phase 12 (5d)
                          → Phase 13 (4d)
                            → Phase 15 (3d)
                              → Phase 16 (3d)
                                → Phase 17 (10d) ← second longest
                                  → Phase 18 (3d)
                                    → Phase 19 (5d)
                                      → Phase 20 (6d)

CRITICAL PATH TOTAL: ~89 engineering days
With 2-engineer parallel tracks: ~55 calendar days (11 weeks)
With 3-engineer parallel tracks: ~40 calendar days (8 weeks)
```

**Phases NOT on the critical path** (can slip without delaying delivery):
- Phase 14 (Emotion Engine) — parallel with Phase 13
- Admin dashboard (deferred to post-MVP)

---

## Appendix D — Parallel Development Opportunities

Teams of 2–3 engineers can work these tracks simultaneously:

### Sprint 1 (Weeks 1–2): Foundation
```
Engineer 1: Phase 0 → Phase 1 → Phase 2 (Auth)
Engineer 2: Phase 0 → Phase 1 → Phase 3 (Database + all migrations)
Engineer 3: Phase 0 → Phase 1 → Phase 4 (WebSocket Infra)
```

### Sprint 2 (Weeks 3–4): Voice Pipeline + Memory
```
Engineer 1: Phase 5 → Phase 6 (Audio + VAD)
Engineer 2: Phase 7 (STT Worker)
Engineer 3: Phase 8 → Phase 9 (Memory + LLM Provider)
```

### Sprint 3 (Weeks 5–6): Engines
```
Engineer 1: Phase 10 → Phase 11 (Prompt Builder + Orchestrator)
Engineer 2: Phase 13 (Evaluation Engine) — after Phase 9
Engineer 3: Phase 14 (Emotion Engine) — after Phase 7+9
```

### Sprint 4 (Weeks 7–8): Integration
```
Engineer 1: Phase 12 (Decision Engine — full modular)
Engineer 2: Phase 15 → Phase 16 (Context Enricher + TTS)
Engineer 3: Phase 17 Frontend — auth + setup pages
```

### Sprint 5 (Weeks 9–10): Frontend + Reports
```
Engineer 1: Phase 17 Frontend — session + report pages
Engineer 2: Phase 18 → Phase 19 (Analytics + Feedback)
Engineer 3: Phase 20 Deployment prep (CI/CD, infra)
```

### Sprint 6 (Week 11): Hardening + Launch
```
All engineers: Integration testing, load testing, bug fixes, prod deploy
```

---

## Appendix E — Sprint Roadmap

| Sprint | Weeks | Goal | Phases | Milestone |
|---|---|---|---|---|
| 1 | 1–2 | Foundation | 0, 1, 2, 3, 4 | Auth working; DB migrated; WS connects |
| 2 | 3–4 | Voice Pipeline | 5, 6, 7, 8, 9 | Audio → VAD → STT → Transcript working |
| 3 | 5–6 | Core Engines | 10, 11, 12 | Text-mode interview end-to-end |
| 4 | 7–8 | Signal Engines + TTS | 13, 14, 15, 16 | Full voice interview with scores + emotions |
| 5 | 9–10 | Frontend + Reports | 17, 18, 19 | Complete user-facing interview experience |
| 6 | 11 | Production | 20 | Live production deployment |

---

## Appendix F — Milestone Checklist

### Milestone 1 — Infrastructure Ready (End of Sprint 1)
- [ ] `docker compose up` starts all services cleanly
- [ ] User can register, login, receive JWT, refresh, logout
- [ ] All 13 DB migrations run successfully on clean PostgreSQL
- [ ] WS connection established, authenticated, ping/pong works
- [ ] CI pipeline runs tests on every PR

### Milestone 2 — Voice Pipeline Live (End of Sprint 2)
- [ ] PCM16 audio transmitted from Flutter to server via binary WS
- [ ] VAD filters silence, emits `speech_start`/`speech_end` events
- [ ] Faster-Whisper produces transcript from speech segment
- [ ] Transcript delivered to client within 2s of speech_end
- [ ] MemoryManager stores and retrieves turns correctly
- [ ] LLMProvider generates text response (Gemini adapter working)

### Milestone 3 — Text-Mode Interview Working (End of Sprint 3)
- [ ] Full interview session (text mode) completes 12 turns end-to-end
- [ ] Topic plan generated at session start
- [ ] Decision Engine selects correct action for every turn scenario
- [ ] Adaptive difficulty changes on score threshold
- [ ] Session status transitions correctly: PENDING → ACTIVE → COMPLETING → COMPLETED
- [ ] All WS events emitted in correct order

### Milestone 4 — Full Voice Interview Working (End of Sprint 4)
- [ ] TTS audio streams to client within 1.5s of `thinking` event
- [ ] Emotion Engine classifies turns and influences difficulty
- [ ] Evaluation Engine scores all 8 dimensions per turn
- [ ] Context Enricher assembles enriched context in < 50ms
- [ ] Fast Path handles repeat/pause/resume without LLM
- [ ] Full voice interview: speak → hear response → speak → full loop

### Milestone 5 — Complete Product (End of Sprint 5)
- [ ] Flutter app: auth, setup, session, report pages all functional
- [ ] Interview report generated within 15s of session end
- [ ] PDF report downloadable
- [ ] History page shows past sessions with scores
- [ ] Analytics computed and visible in report
- [ ] WS reconnect flow recovers session within 60s

### Milestone 6 — Production Deployed (End of Sprint 6)
- [ ] Load test: 100 concurrent sessions, P95 turn < 4s, error rate < 0.5%
- [ ] Grafana dashboards live with all 4 panels
- [ ] PagerDuty alerting configured and tested
- [ ] CI/CD deploys to production in < 5 minutes
- [ ] Smoke tests pass on production post-deploy
- [ ] Security scan: 0 high/critical vulnerabilities
- [ ] All runbooks reviewed by engineering team

---

## Appendix G — Recommended Implementation Order (Single Engineer)

If building solo or with a very small team, follow this exact order to always have a runnable system:

```
Week 1:   Phase 0 + Phase 1       → Scaffold up, devenv ready
Week 1:   Phase 2                 → Can log in
Week 2:   Phase 3                 → DB fully migrated
Week 2:   Phase 4                 → WebSocket connects
Week 3:   Phase 5 + Phase 6       → Audio + VAD pipeline
Week 3:   Phase 7                 → Transcription working
Week 4:   Phase 8 + Phase 9       → Memory + LLM working
Week 4:   Phase 10 + Phase 11     → Orchestrator with stub Decision Engine
Week 5:   Phase 16                → TTS live (voice interview works, basic)
Week 5:   Phase 12                → Full adaptive Decision Engine
Week 6:   Phase 13 + Phase 14     → Evaluation + Emotion
Week 6:   Phase 15                → Context Enricher + Fast Path
Week 7:   Phase 17 (backend APIs) → All REST endpoints complete
Week 8:   Phase 17 (Flutter UI)   → Full mobile/web app
Week 9:   Phase 18 + Phase 19     → Analytics + Reports
Week 10:  Phase 20                → Deploy to production
```

**Key principle:** After Week 5, you have a complete (though unpolished) voice interview experience. Weeks 6–10 make it smarter, more insightful, and production-ready.

---

## Appendix H — Complexity Summary

| Phase | Name | Complexity | Est. Days |
|---|---|---|---|
| 0 | Development Environment | LOW | 1–2 |
| 1 | Project Scaffold | LOW | 1–2 |
| 2 | Authentication | MEDIUM | 3–4 |
| 3 | Database & Repositories | MEDIUM | 3–4 |
| 4 | WebSocket Infrastructure | HIGH | 4–5 |
| 5 | Voice Streaming | MEDIUM | 3–4 |
| 6 | Voice Activity Detection | MEDIUM | 3–4 |
| 7 | Speech-to-Text | HIGH | 4–5 |
| 8 | Conversation Memory | MEDIUM | 3–4 |
| 9 | LLM Provider Abstraction | HIGH | 4–5 |
| 10 | Prompt Builder | MEDIUM | 3 |
| 11 | Interview Orchestrator | VERY HIGH | 6–8 |
| 12 | Decision Engine (Modular) | HIGH | 4–5 |
| 13 | Evaluation Engine | MEDIUM | 3–4 |
| 14 | Emotion Engine | MEDIUM | 3–4 |
| 15 | Context Enrichment Layer | MEDIUM | 3 |
| 16 | Text-to-Speech | MEDIUM | 3 |
| 17 | Frontend Integration | VERY HIGH | 8–10 |
| 18 | Interview Analytics | MEDIUM | 3 |
| 19 | Feedback Engine & Reports | HIGH | 4–5 |
| 20 | Deployment & Hardening | HIGH | 5–6 |
| | **TOTAL (sequential)** | | **~82–101 days** |
| | **TOTAL (3 engineers parallel)** | | **~35–42 days** |

---

*End of Engineering Implementation Plan — Version 1.0.0*

*This document is the single source of truth for build order. Update it as implementation decisions evolve. Never start a phase without reading its dependencies section.*
