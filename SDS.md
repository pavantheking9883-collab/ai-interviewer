# Software Design Specification (SDS)
# AI Interview Preparation Platform

**Version:** 1.1.0  
**Status:** Draft — Architectural Enhancement Pass  
**Date:** July 5, 2026  
**Author:** System Architecture Team

> **v1.1 Change Summary:** Added Voice Activity Detection (VAD), Emotion & Behavioral Analysis Engine, split Decision Engine into five focused modules, dedicated Evaluation Engine, Fast Path Optimization Layer, Rich Persona System v2, Event Bus Architecture, Interview Analytics Engine, extended LLM Provider interface, Context Enrichment Layer, Multi-Interviewer Collaboration Engine, and a full Architectural Review section. All existing content preserved.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [System Architecture Overview](#2-system-architecture-overview)
3. [Folder Structure](#3-folder-structure)
4. [Backend Architecture](#4-backend-architecture)
5. [Frontend Architecture](#5-frontend-architecture)
6. [Database Schema](#6-database-schema)
7. [API Reference](#7-api-reference)
8. [WebSocket Event Flow](#8-websocket-event-flow)
9. [Authentication Flow](#9-authentication-flow)
10. [Interview Lifecycle](#10-interview-lifecycle)
11. [Conversation Memory Architecture](#11-conversation-memory-architecture)
12. [Interview Orchestrator Architecture](#12-interview-orchestrator-architecture)
13. [Decision Engine Architecture](#13-decision-engine-architecture)
14. [Prompt Builder Architecture](#14-prompt-builder-architecture)
15. [Scoring Engine Architecture](#15-scoring-engine-architecture)
16. [Feedback Engine Architecture](#16-feedback-engine-architecture)
17. [Resume Parsing Flow](#17-resume-parsing-flow)
18. [Job Description Parsing Flow](#18-job-description-parsing-flow)
19. [Sequence Diagrams](#19-sequence-diagrams)
20. [State Diagrams](#20-state-diagrams)
21. [Error Handling Strategy](#21-error-handling-strategy)
22. [Logging Strategy](#22-logging-strategy)
23. [Security Best Practices](#23-security-best-practices)
24. [Scalability Strategy](#24-scalability-strategy)
25. [Deployment Architecture](#25-deployment-architecture)
26. [Future Features](#26-future-features)
27. [Appendix A: Technology Stack Summary](#appendix-a-technology-stack-summary)
28. [Appendix B: Design Decision Log](#appendix-b-design-decision-log)

**v1.1 Enhancement Sections**

29. [Voice Activity Detection (VAD)](#29-voice-activity-detection-vad)
30. [Emotion & Behavioral Analysis Engine](#30-emotion--behavioral-analysis-engine)
31. [Decision Engine — Modular Decomposition](#31-decision-engine--modular-decomposition)
32. [Evaluation Engine](#32-evaluation-engine)
33. [Fast Path Optimization Layer](#33-fast-path-optimization-layer)
34. [Rich AI Persona System v2](#34-rich-ai-persona-system-v2)
35. [Event Bus Architecture](#35-event-bus-architecture)
36. [Interview Analytics Engine](#36-interview-analytics-engine)
37. [LLM Provider Interface — Extended](#37-llm-provider-interface--extended)
38. [Context Enrichment Layer](#38-context-enrichment-layer)
39. [Multi-Interviewer Collaboration Engine](#39-multi-interviewer-collaboration-engine)
40. [Architectural Review — Coupling, Risks & Improvements](#40-architectural-review--coupling-risks--improvements)

---
## 1. Executive Summary

The AI Interview Preparation Platform is a real-time, voice-driven application that enables job seekers to practice interviews with AI interviewers. The system delivers adaptive, context-aware conversations using a pipeline of Speech-to-Text (STT), a Large Language Model (LLM), and Text-to-Speech (TTS) — all stitched together through a stateful WebSocket session managed by a central Interview Orchestrator.

The platform follows Clean Architecture principles. Every infrastructure concern — LLM provider, STT engine, TTS engine, database — is hidden behind an abstraction interface, ensuring the application core remains stable as underlying technology evolves.

### Key Design Goals

| Goal | Approach |
|---|---|
| Natural voice conversation | Streaming STT + streaming TTS over WebSocket |
| Silence filtering | VAD layer before STT — eliminates noise, reduces LLM calls, cuts latency |
| Adaptive questioning | Five-module Decision Engine reads context, emotion, and scores |
| Emotion-aware interviewing | Emotion Engine adjusts difficulty and tone in real-time |
| LLM portability | Extended LLM Provider Interface with streaming, function calling, embeddings |
| Context richness | Context Enrichment Layer assembles all signals before every LLM call |
| Modular domain logic | Event Bus decouples all modules; bounded contexts remain independent |
| Horizontal scalability | Stateless API workers + Redis session store + message queue |
| Panel intelligence | Collaboration Engine shares observations across AI interviewers |
| Security | JWT RS256 auth, per-tenant data isolation, input validation at every boundary |

---

## 2. System Architecture Overview

### 2.1 High-Level Component Map

```
+------------------------------------------------------------------+
|                         Flutter Client                           |
|  +-----------+  +----------+  +----------+  +----------------+  |
|  | Audio     |  | Chat UI  |  | Report   |  | Profile/Resume |  |
|  | Capture   |  | Overlay  |  | Viewer   |  | Upload         |  |
|  +-----------+  +----------+  +----------+  +----------------+  |
|                    WebSocket / HTTPS                              |
+------------------------------+-----------------------------------+
                               |
+------------------------------v-----------------------------------+
|             API Gateway / Load Balancer                          |
|             (nginx / AWS ALB / Cloudflare)                       |
+---------------+-------------------------+------------------------+
                |                         |
+---------------v-----------+  +----------v---------------------+
|  FastAPI REST Service     |  |  FastAPI WebSocket Service     |
|  Auth, Users, Resumes,    |  |  Interview Session Handler,    |
|  Interviews, Reports,     |  |  Audio Stream Handler,         |
|  History, Analytics       |  |  TTS Stream, Event Bus         |
+---------------+-----------+  +----------+---------------------+
                +-----------------+--------+
                                  |
+----------------------------------v-------------------------------+
|                         Event Bus                                |
|          (Redis Pub/Sub — decouples all core modules)            |
+---+----------+----------+----------+----------+----------+-------+
    |          |          |          |          |          |
+---v---+ +----v---+ +----v---+ +----v---+ +----v---+ +----v-----+
|  VAD  | |Emotion | | Eval   | |Context | | Fast   | | Collab   |
| Layer | |Engine  | |Engine  | |Enrich  | | Path   | | Engine   |
+---+---+ +----+---+ +----+---+ +----+---+ +----+---+ +----+-----+
    |           |          |          |          |          |
+---v-----------v----------v----------v----------v----------v-----+
|                      Application Core                            |
|  +------------------------------------------------------------+  |
|  |               Interview Orchestrator                       |  |
|  | ConvStrategy | DiffEngine | TopicPlanner | TurnMgr | Flow  |  |
|  +------------------------------------------------------------+  |
|  | Prompt Builder | Memory Manager | Context Window Assembler |  |
|  +------------------------------------------------------------+  |
|  | Evaluation Engine | Feedback Engine | Analytics Engine     |  |
|  +------------------------------------------------------------+  |
|  | Resume/JD Parser  | Scoring Engine  | Collaboration Engine |  |
|  +------------------------------------------------------------+  |
+----------------------------------+-------------------------------+
                                   |
+----------------------------------v-------------------------------+
|                    Infrastructure Layer                          |
|  +------------+  +-------------+  +----------+  +-----------+  |
|  | LLM        |  | VAD+STT     |  | TTS      |  | Storage   |  |
|  | Provider   |  | Pipeline    |  | Provider |  | Provider  |  |
|  | (extended) |  | (Silero+    |  | Edge TTS |  | PG/Redis  |  |
|  |            |  |  Whisper)   |  |          |  | /S3       |  |
|  +------------+  +-------------+  +----------+  +-----------+  |
+------------------------------------------------------------------+
```

### 2.2 Bounded Contexts

| Context | Responsibility |
|---|---|
| **Identity** | Registration, login, JWT issuance, refresh, logout |
| **Profile** | User profile, resume storage, parsed resume cache |
| **Interview** | Session lifecycle, question sequencing, scoring |
| **Conversation** | Turn-by-turn memory, context window management |
| **Feedback** | Post-interview AI analysis, report generation |
| **History** | Past interview records and aggregate statistics |
| **Emotion** | Real-time behavioral signal extraction and interview adaptation |
| **Evaluation** | Multi-dimensional answer evaluation independent of LLM progression logic |
| **Analytics** | Session-level speech and coverage metrics |
| **Collaboration** | Cross-persona observation sharing in panel interviews |
| **Notification** | Email / in-app alerts (future phase) |

---

## 3. Folder Structure

### 3.1 Backend — `backend/`

```
backend/
+-- app/
|   +-- main.py                       # FastAPI app factory, lifespan, middleware
|   +-- config.py                     # pydantic-settings, all env-driven config
|   +-- dependencies.py               # FastAPI DI providers
|   |
|   +-- api/
|   |   +-- v1/
|   |   |   +-- routers/
|   |   |       +-- auth.py
|   |   |       +-- users.py
|   |   |       +-- resumes.py
|   |   |       +-- interviews.py
|   |   |       +-- reports.py
|   |   |       +-- history.py
|   |   +-- ws/
|   |       +-- interview_ws.py       # /ws/interview/{session_id}
|   |       +-- audio_ws.py           # /ws/audio/{session_id}
|   |
|   +-- core/
|   |   +-- interview/
|   |   |   +-- orchestrator.py       # Central session coordinator
|   |   |   +-- decision/             # Decomposed Decision Engine (Section 31)
|   |   |   |   +-- conversation_strategy.py
|   |   |   |   +-- difficulty_engine.py
|   |   |   |   +-- topic_planner.py
|   |   |   |   +-- turn_manager.py
|   |   |   |   +-- flow_controller.py
|   |   |   +-- prompt_builder.py     # LLM prompt assembly
|   |   |   +-- scoring_engine.py     # Per-answer rubric scorer
|   |   |   +-- evaluation_engine.py  # Multi-dimension evaluation (Section 32)
|   |   |   +-- feedback_engine.py    # Post-interview report synthesis
|   |   |   +-- fast_path.py          # Fast Path command router (Section 33)
|   |   |   +-- analytics_engine.py   # Session speech/coverage analytics (Section 36)
|   |   |   +-- collaboration_engine.py  # Multi-persona panel logic (Section 39)
|   |   |   +-- prompts/
|   |   |       +-- system/           # base_system.j2, technical.j2, hr.j2, behavioral.j2
|   |   |       +-- questions/        # opening.j2, next_main.j2, followup.j2, repeat.j2, closing.j2
|   |   |       +-- scoring/          # score_answer.j2
|   |   |       +-- evaluation/       # evaluate_answer.j2
|   |   |       +-- feedback/         # generate_report.j2
|   |   +-- emotion/
|   |   |   +-- emotion_engine.py     # Behavioral signal analysis (Section 30)
|   |   |   +-- signal_extractor.py   # Extract pace, hesitation, energy from audio metadata
|   |   +-- context/
|   |   |   +-- context_enricher.py   # Context Enrichment Layer (Section 38)
|   |   +-- conversation/
|   |   |   +-- memory_manager.py     # Sliding window + summary memory
|   |   |   +-- context_window.py     # Assembles final context string
|   |   +-- resume/
|   |   |   +-- parser.py             # Text extraction + LLM structuring
|   |   +-- jd/
|   |       +-- parser.py             # JD extraction + LLM structuring
|   |
|   +-- domain/
|   |   +-- entities/
|   |   |   +-- user.py
|   |   |   +-- resume.py
|   |   |   +-- interview_session.py
|   |   |   +-- question.py
|   |   |   +-- answer.py
|   |   |   +-- score.py
|   |   |   +-- feedback.py
|   |   |   +-- report.py
|   |   +-- value_objects/
|   |       +-- interview_type.py     # HR | TECHNICAL | BEHAVIORAL | MIXED
|   |       +-- difficulty_level.py   # EASY | MEDIUM | HARD | ADAPTIVE
|   |       +-- session_status.py     # PENDING | ACTIVE | PAUSED | COMPLETED | FAILED | ABANDONED
|   |
|   +-- ports/
|   |   +-- llm_provider.py           # Abstract: generate(), stream_generate(), embed(), function_call()
|   |   +-- stt_provider.py           # Abstract: transcribe(), stream_transcribe()
|   |   +-- vad_provider.py           # Abstract: detect_speech(), stream_vad()  [NEW]
|   |   +-- tts_provider.py           # Abstract: synthesize(), stream_synthesize()
|   |   +-- storage_provider.py       # Abstract: save(), load(), delete()
|   |   +-- cache_provider.py         # Abstract: get(), set(), invalidate()
|   |   +-- event_bus.py              # Abstract: publish(), subscribe()  [NEW]
|   |
|   +-- adapters/
|   |   +-- llm/
|   |   |   +-- gemini_adapter.py
|   |   |   +-- ollama_adapter.py     # Qwen, Llama, Mistral via Ollama
|   |   |   +-- openai_adapter.py     # Future drop-in
|   |   |   +-- llm_factory.py        # Reads LLM_PROVIDER env var
|   |   +-- stt/
|   |   |   +-- faster_whisper_adapter.py
|   |   |   +-- stt_factory.py
|   |   +-- vad/
|   |   |   +-- silero_vad_adapter.py   # Silero VAD (recommended)  [NEW]
|   |   |   +-- webrtc_vad_adapter.py   # WebRTC VAD (lightweight fallback)  [NEW]
|   |   |   +-- vad_factory.py
|   |   +-- tts/
|   |   |   +-- edge_tts_adapter.py
|   |   |   +-- tts_factory.py
|   |   +-- storage/
|   |   |   +-- s3_adapter.py
|   |   |   +-- local_fs_adapter.py
|   |   |   +-- storage_factory.py
|   |   +-- cache/
|   |   |   +-- redis_adapter.py
|   |   |   +-- inmemory_adapter.py   # Dev/test only
|   |   +-- events/
|   |       +-- redis_event_bus_adapter.py  # Redis Pub/Sub event bus  [NEW]
|   |       +-- inmemory_event_bus_adapter.py  # Dev/test only  [NEW]
|   |
|   +-- infrastructure/
|   |   +-- database/
|   |   |   +-- base.py               # SQLAlchemy declarative base
|   |   |   +-- session.py            # Async session factory
|   |   |   +-- models/               # ORM models mirroring domain entities
|   |   +-- repositories/
|   |   |   +-- user_repository.py
|   |   |   +-- resume_repository.py
|   |   |   +-- interview_repository.py
|   |   |   +-- question_repository.py
|   |   |   +-- report_repository.py
|   |   +-- redis/
|   |       +-- session_store.py      # Active session state in Redis
|   |
|   +-- shared/
|       +-- exceptions.py             # Full domain exception hierarchy
|       +-- events.py                 # Domain events (SessionStarted, TurnCompleted, etc.)
|       +-- utils/
|       |   +-- audio.py
|       |   +-- text.py
|       |   +-- datetime_utils.py
|       +-- logging/
|           +-- logger.py
|           +-- formatters.py
|
+-- alembic/
|   +-- env.py
|   +-- versions/
+-- tests/
|   +-- unit/
|   +-- integration/
|   +-- e2e/
+-- config/
|   +-- personas/
|       +-- default.yaml
|       +-- senior_engineer.yaml
|       +-- hr_manager.yaml
|       +-- eng_manager.yaml
+-- scripts/
|   +-- seed_questions.py
|   +-- smoke_test.py
+-- Dockerfile
+-- docker-compose.yml
+-- pyproject.toml
+-- .env.example
```

### 3.2 Frontend — `frontend/`

```
frontend/
+-- lib/
|   +-- main.dart
|   +-- app.dart                      # Root widget, go_router, ThemeData
|   +-- core/
|   |   +-- config/
|   |   |   +-- app_config.dart       # API_URL, WS_URL from env
|   |   |   +-- theme.dart
|   |   +-- network/
|   |   |   +-- api_client.dart       # Dio + auth interceptor + retry
|   |   |   +-- ws_client.dart        # WebSocket lifecycle manager
|   |   +-- auth/
|   |   |   +-- token_storage.dart    # flutter_secure_storage wrapper
|   |   +-- error/
|   |       +-- failures.dart
|   +-- features/
|   |   +-- auth/
|   |   |   +-- data/datasources/ models/ repositories/
|   |   |   +-- domain/entities/ repositories/ usecases/
|   |   |   +-- presentation/bloc/ pages/ widgets/
|   |   +-- profile/
|   |   |   +-- data/ domain/ presentation/
|   |   +-- resume/
|   |   |   +-- data/ domain/ presentation/
|   |   +-- interview/
|   |   |   +-- data/
|   |   |   |   +-- datasources/
|   |   |   |   |   +-- interview_remote_datasource.dart
|   |   |   |   |   +-- interview_ws_datasource.dart
|   |   |   |   +-- models/
|   |   |   |   +-- repositories/
|   |   |   +-- domain/
|   |   |   |   +-- entities/
|   |   |   |   +-- repositories/
|   |   |   |   +-- usecases/
|   |   |   +-- presentation/
|   |   |       +-- bloc/
|   |   |       +-- pages/
|   |   |       |   +-- interview_setup_page.dart
|   |   |       |   +-- interview_session_page.dart
|   |   |       |   +-- interview_report_page.dart
|   |   |       +-- widgets/
|   |   |           +-- voice_waveform_widget.dart
|   |   |           +-- transcript_overlay.dart
|   |   |           +-- question_card.dart
|   |   |           +-- interviewer_avatar.dart
|   |   |           +-- session_timer_widget.dart
|   |   +-- history/
|   |   |   +-- data/ domain/ presentation/
|   |   +-- report/
|   |       +-- data/ domain/ presentation/
|   +-- shared/
|       +-- widgets/
|       +-- extensions/
|       +-- constants/
+-- test/
+-- pubspec.yaml
```

---

## 4. Backend Architecture

### 4.1 Clean Architecture Layers

```
API Layer (api/)
  HTTP routes and WebSocket handlers
  Pydantic input validation only
  No business logic — delegates to core layer
        |
        v
Core / Application Layer (core/)
  Orchestrator, Engines, Parsers
  Calls Ports only — never Adapters directly
  Stateless pure logic
        |
        v
Domain Layer (domain/)
  Entities, Value Objects, Domain Events
  Zero external library dependencies
        |
        v
Ports Layer (ports/)
  Abstract interfaces for all I/O boundaries
  Defines contracts, not implementations
        |
        v
Adapters Layer (adapters/)
  Concrete implementations of every port
  Gemini, Whisper, Edge TTS, S3, Redis
  Swappable via factory + single env var
        |
        v
Infrastructure Layer (infrastructure/)
  SQLAlchemy ORM, Alembic migrations
  Redis client, Repository implementations
```

### 4.2 LLM Provider Abstraction — The Critical Design

The entire interview logic never imports or references Gemini directly. All LLM calls go through the port.

```python
# ports/llm_provider.py  (conceptual — not implementation code)
class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, prompt: str, config: LLMConfig) -> LLMResponse: ...

    @abstractmethod
    async def stream_generate(self, prompt: str, config: LLMConfig) -> AsyncIterator[str]: ...

    @abstractmethod
    async def embed(self, text: str) -> List[float]: ...  # semantic search, future


# adapters/llm/llm_factory.py
LLM_REGISTRY = {
    "gemini": GeminiAdapter,
    "openai": OpenAIAdapter,
    "ollama": OllamaAdapter,   # covers Qwen, Llama, Mistral running locally
}

def get_llm_provider(settings: Settings) -> LLMProvider:
    return LLM_REGISTRY[settings.LLM_PROVIDER]()
```

**To swap from Gemini to Qwen:** set `LLM_PROVIDER=ollama` in `.env`. Zero code changes.

### 4.3 Real-Time Audio Pipeline (with VAD)

```
Client mic audio (PCM chunks over WebSocket)
        |
        v
AudioStreamHandler  — receives binary frames, validates size/seq
        |
        v
VADProvider.stream_vad()                  [NEW — Section 29]
  - Filters silence frames in real-time
  - Only passes speech frames downstream
  - Emits: speech_start, speech_end events to client
        |  (speech frames only)
        v
FasterWhisperAdapter.stream_transcribe()
        |  emits: transcript_partial (live), transcript_final (complete)
        v
EmotionEngine.analyze_async(audio_meta, transcript)  [NEW — Section 30, non-blocking]
        |
        v
ContextEnricher.build(session_id)         [NEW — Section 38]
        |  (enriched context: resume + JD + memory + emotion + scores + state)
        v
FastPathRouter.check(transcript)          [NEW — Section 33]
  - IF simple command detected (repeat/pause/etc.): handle immediately, skip LLM
  - ELSE: continue to orchestrator
        |
        v
InterviewOrchestrator.on_transcript(enriched_context, session_id)
        |
        v
MemoryManager.add_user_turn(text)
        |
        v
[Modular Decision Engine — Section 31]
  ConversationStrategyEngine
  DifficultyEngine
  TopicPlanner
  TurnManager
  InterviewFlowController
        |
        v
PromptBuilder.build(enriched_context, action, config)
        |
        v
LLMProvider.stream_generate(prompt)   ← token stream
        |
        v
EdgeTTSAdapter.stream_synthesize(token_stream)   ← audio chunks
        |
        v
WebSocket → Client (audio played in real-time)
        |
        v
MemoryManager.add_assistant_turn(full_text)
EvaluationEngine.evaluate_async(turn)   [NEW — Section 32, fire-and-forget]
AnalyticsEngine.record_turn(turn_meta)  [NEW — Section 36, fire-and-forget]
EventBus.publish(TurnCompleted)         [NEW — Section 35]
```

### 4.4 STT Worker Separation

Faster-Whisper is CPU/GPU intensive. It runs as a separate worker process:

```
WS Worker
  receives audio chunks
  publishes to Redis Stream: "audio:session:{id}"
        |
        v
STT Worker Pool (GPU containers, independent scale)
  consumes from stream
  transcribes chunk
  publishes result to Redis channel: "transcript:session:{id}"
        |
        v
WS Worker
  subscribed to transcript channel
  forwards partial/final events to client WebSocket
```

---

## 5. Frontend Architecture

### 5.1 Pattern

Feature-first Clean Architecture with flutter_bloc state management.

```
feature/
  data/
    datasources/   — raw HTTP calls (Dio) and WebSocket calls
    models/        — JSON serialization, extends domain entities
    repositories/  — concrete implementations of domain contracts
  domain/
    entities/      — pure immutable Dart classes (freezed)
    repositories/  — abstract contracts
    usecases/      — single-responsibility business operations
  presentation/
    bloc/          — BLoC events, states, transformations
    pages/         — full screens
    widgets/       — reusable UI components
```

### 5.2 Flutter Package Dependencies

| Package | Purpose |
|---|---|
| `flutter_bloc` | State management |
| `dio` | HTTP client with interceptors |
| `web_socket_channel` | WebSocket client |
| `record` | Microphone capture |
| `just_audio` | TTS audio playback |
| `flutter_secure_storage` | Secure JWT token storage |
| `go_router` | Declarative navigation |
| `file_picker` | Resume PDF/DOCX upload |
| `freezed` | Immutable data classes |
| `get_it` | Service locator / dependency injection |
| `json_annotation` + `json_serializable` | JSON serialization codegen |

### 5.3 Interview Session Page — Component Tree

```
InterviewSessionPage
  +-- InterviewerAvatarWidget      animated; reflects SPEAKING / LISTENING state
  +-- VoiceWaveformWidget          real-time audio amplitude visualization
  +-- TranscriptOverlayWidget      rolling conversation display
  |     +-- UserTurnCard
  |     +-- AITurnCard
  +-- ControlBarWidget
  |     +-- MuteButton
  |     +-- PauseButton
  |     +-- EndInterviewButton
  +-- SessionTimerWidget
```

### 5.4 Client WebSocket State Machine

```
    IDLE
      | user taps "Start Interview"
      v
  CONNECTING
      | 101 handshake complete
      v
  AUTHENTICATING
      | WS JWT validated by server
      v
    READY
      | client sends session_ready event
      v
INTERVIEWER_SPEAKING  <------------------------------------------+
      | audio_end received; all audio chunks played               |
      v                                                           |
  USER_SPEAKING                                                   |
      | VAD detects silence OR user taps stop                     |
      v                                                           |
  PROCESSING                                                      |
      | thinking -> audio_chunks -> audio_end                     |
      +-----------------------------------------------------------+
      |
      | report_ready event received
      v
  COMPLETING
      |
      v
  COMPLETED
```

---

## 6. Database Schema

### 6.1 Technology Decisions

| Store | Technology | Reason |
|---|---|---|
| Primary DB | PostgreSQL 16 | ACID, JSONB for flexible metadata, asyncpg support |
| Session cache | Redis 7 | Sub-ms session state reads, native Pub/Sub, TTL support |
| File storage | S3 / MinIO | Scalable object store, presigned URL security, CDN-ready |

### 6.2 Entity Relationship

```
users
  +--< resumes              (1:many)
  +--< job_descriptions     (1:many)
  +--< interview_sessions   (1:many)
          +--< questions    (1:many per session)
          |       +--< answers   (1:1 per question)
          |               +--< scores  (1:1 per answer)
          +--< reports     (1:1 per session)
                  +--< feedback_items  (1:many per report)
```

### 6.3 SQL Table Definitions

```sql
-- Users
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    avatar_url      TEXT,
    is_active       BOOLEAN DEFAULT TRUE,
    is_verified     BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Resumes
CREATE TABLE resumes (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_name    VARCHAR(255) NOT NULL,
    file_url     TEXT NOT NULL,
    file_type    VARCHAR(20) NOT NULL,           -- pdf | docx
    raw_text     TEXT,
    parsed_data  JSONB,                          -- skills, experience, education (structured)
    parse_status VARCHAR(20) DEFAULT 'PENDING',  -- PENDING|PARSING|READY|FAILED
    is_active    BOOLEAN DEFAULT TRUE,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

-- Job Descriptions
CREATE TABLE job_descriptions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(255) NOT NULL,
    company     VARCHAR(255),
    raw_text    TEXT NOT NULL,
    parsed_data JSONB,                           -- required_skills, responsibilities, topics
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Interview Sessions
CREATE TABLE interview_sessions (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    resume_id      UUID REFERENCES resumes(id),
    jd_id          UUID REFERENCES job_descriptions(id),
    interview_type VARCHAR(30) NOT NULL,         -- HR|TECHNICAL|BEHAVIORAL|MIXED
    difficulty     VARCHAR(20) NOT NULL,         -- EASY|MEDIUM|HARD|ADAPTIVE
    persona_id     VARCHAR(50) DEFAULT 'default',
    status         VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    language       VARCHAR(10) DEFAULT 'en',
    started_at     TIMESTAMPTZ,
    ended_at       TIMESTAMPTZ,
    duration_secs  INTEGER,
    config         JSONB,                        -- max_questions, topic_weights
    metadata       JSONB,                        -- client info, app version
    created_at     TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_sessions_user_id ON interview_sessions(user_id);
CREATE INDEX idx_sessions_status  ON interview_sessions(status);

-- Questions
CREATE TABLE questions (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id    UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    sequence_no   INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    question_type VARCHAR(30) NOT NULL,         -- OPENING|TECHNICAL|BEHAVIORAL|FOLLOWUP|CLOSING
    topic         VARCHAR(100),
    source        VARCHAR(20) DEFAULT 'AI',     -- AI | LIBRARY
    generated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Answers
CREATE TABLE answers (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id     UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    session_id      UUID NOT NULL REFERENCES interview_sessions(id),
    transcript_text TEXT NOT NULL,
    audio_url       TEXT,                       -- optional recording
    duration_secs   FLOAT,
    stt_confidence  FLOAT,
    answered_at     TIMESTAMPTZ DEFAULT NOW()
);

-- Scores (async, populated after each turn)
CREATE TABLE scores (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    answer_id       UUID NOT NULL REFERENCES answers(id) ON DELETE CASCADE,
    session_id      UUID NOT NULL REFERENCES interview_sessions(id),
    relevance       FLOAT,    -- 0.0-10.0: did answer address the question?
    clarity         FLOAT,    -- 0.0-10.0: structure and articulation
    depth           FLOAT,    -- 0.0-10.0: technical/conceptual detail
    confidence_tone FLOAT,    -- 0.0-10.0: conviction shown in answer
    overall         FLOAT,    -- weighted aggregate
    reasoning       TEXT,     -- LLM explanation for scores
    scored_at       TIMESTAMPTZ DEFAULT NOW()
);

-- Reports
CREATE TABLE reports (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id       UUID NOT NULL UNIQUE REFERENCES interview_sessions(id),
    user_id          UUID NOT NULL REFERENCES users(id),
    overall_score    FLOAT,
    summary          TEXT,
    strengths        JSONB,
    weaknesses       JSONB,
    improvement_plan JSONB,
    raw_analysis     JSONB,    -- full LLM response for future reprocessing
    pdf_url          TEXT,
    generated_at     TIMESTAMPTZ DEFAULT NOW()
);

-- Feedback Items (per-dimension breakdown within a report)
CREATE TABLE feedback_items (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id     UUID NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    dimension     VARCHAR(50) NOT NULL,   -- "Technical", "Communication", etc.
    score         FLOAT,
    feedback_text TEXT NOT NULL,
    examples      JSONB,                 -- quoted answer excerpts
    priority      VARCHAR(10) DEFAULT 'MEDIUM'  -- HIGH|MEDIUM|LOW
);

-- Question Library (seeded, not user-specific)
CREATE TABLE question_library (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_text TEXT NOT NULL,
    interview_type VARCHAR(30) NOT NULL,
    topic         VARCHAR(100),
    difficulty    VARCHAR(20),
    tags          JSONB,
    is_active     BOOLEAN DEFAULT TRUE
);

-- Emotion Snapshots (per-turn behavioral signals)  [NEW v1.1]
CREATE TABLE emotion_snapshots (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id      UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    answer_id       UUID REFERENCES answers(id),
    turn_no         INTEGER NOT NULL,
    confidence      FLOAT,        -- 0.0-1.0
    nervousness     FLOAT,
    excitement      FLOAT,
    confusion       FLOAT,
    frustration     FLOAT,
    speaking_pace   FLOAT,        -- words per minute
    hesitation_rate FLOAT,        -- hesitation events per minute
    energy_level    FLOAT,
    dominant_signal VARCHAR(30),  -- highest detected emotion label
    raw_signals     JSONB,        -- full signal vector for future analysis
    captured_at     TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_emotion_session ON emotion_snapshots(session_id);

-- Evaluation Records (multi-dimension per-answer)  [NEW v1.1]
CREATE TABLE evaluation_records (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    answer_id           UUID NOT NULL REFERENCES answers(id) ON DELETE CASCADE,
    session_id          UUID NOT NULL REFERENCES interview_sessions(id),
    technical_accuracy  FLOAT,   -- 0.0-10.0
    communication       FLOAT,
    confidence_score    FLOAT,
    grammar             FLOAT,
    vocabulary          FLOAT,
    reasoning           FLOAT,
    completeness        FLOAT,
    relevance           FLOAT,
    overall             FLOAT,   -- weighted aggregate
    reasoning_text      TEXT,
    evaluated_at        TIMESTAMPTZ DEFAULT NOW()
);

-- Session Analytics  [NEW v1.1]
CREATE TABLE session_analytics (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id            UUID NOT NULL UNIQUE REFERENCES interview_sessions(id),
    user_id               UUID NOT NULL REFERENCES users(id),
    avg_answer_length_words INTEGER,
    total_user_speaking_secs FLOAT,
    total_ai_speaking_secs  FLOAT,
    total_silence_secs      FLOAT,
    filler_word_count       INTEGER,
    filler_words_detected   JSONB,       -- { "um": 12, "like": 8 }
    vocabulary_richness     FLOAT,       -- type-token ratio
    avg_speaking_speed_wpm  FLOAT,
    question_coverage_pct   FLOAT,       -- % of planned topics asked
    topic_coverage          JSONB,       -- per-topic coverage detail
    difficulty_progression  JSONB,       -- difficulty level per turn
    computed_at             TIMESTAMPTZ DEFAULT NOW()
);

-- Collaboration Notes (cross-persona panel observations)  [NEW v1.1]
CREATE TABLE collaboration_notes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id      UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    from_persona_id VARCHAR(50) NOT NULL,
    observation     TEXT NOT NULL,
    dimension       VARCHAR(50),         -- "technical", "communication", "leadership"
    sentiment       VARCHAR(20),         -- POSITIVE | NEUTRAL | CONCERN
    turn_no         INTEGER,
    noted_at        TIMESTAMPTZ DEFAULT NOW()
);
```

### 6.4 Redis Key Patterns

| Key | Type | TTL | Value |
|---|---|---|---|
| `session:{id}:state` | Hash | 4h | status, turn_count, current_difficulty |
| `session:{id}:memory` | List | 4h | Serialized ConversationTurn JSON objects |
| `session:{id}:context` | String | 4h | Assembled context window (ready for LLM) |
| `session:{id}:topic_plan` | String | 4h | Topic plan JSON |
| `session:{id}:emotion` | Hash | 4h | Latest emotion snapshot per signal |
| `session:{id}:evaluation` | List | 4h | Per-turn EvaluationRecord JSON (latest N) |
| `session:{id}:analytics` | Hash | 4h | Running analytics counters |
| `session:{id}:collab_notes` | List | 4h | Cross-persona collaboration notes |
| `session:{id}:fast_path` | String | 4h | Last fast-path command handled |
| `user:{id}:rate_limit` | String | 60s | Request count |
| `token:blacklist:{jti}` | String | token TTL | "revoked" |
| `event_bus:{channel}` | Pub/Sub | N/A | Domain event payloads |

---

## 7. API Reference

### 7.1 Authentication

| Method | Path | Description | Auth |
|---|---|---|---|
| POST | `/api/v1/auth/register` | Create account | Public |
| POST | `/api/v1/auth/login` | Login, get JWT pair | Public |
| POST | `/api/v1/auth/refresh` | Refresh access token | Refresh token |
| POST | `/api/v1/auth/logout` | Revoke tokens | Bearer |
| POST | `/api/v1/auth/forgot-password` | Send reset email | Public |
| POST | `/api/v1/auth/reset-password` | Complete reset | Reset token |
| GET  | `/api/v1/auth/verify-email/{token}` | Verify email | Public |

### 7.2 Users

| Method | Path | Description | Auth |
|---|---|---|---|
| GET    | `/api/v1/users/me` | Get profile | Bearer |
| PUT    | `/api/v1/users/me` | Update profile | Bearer |
| PUT    | `/api/v1/users/me/password` | Change password | Bearer |
| DELETE | `/api/v1/users/me` | Delete account | Bearer |
| PUT    | `/api/v1/users/me/avatar` | Upload avatar | Bearer |

### 7.3 Resumes

| Method | Path | Description | Auth |
|---|---|---|---|
| POST   | `/api/v1/resumes` | Upload resume (PDF/DOCX) | Bearer |
| GET    | `/api/v1/resumes` | List resumes | Bearer |
| GET    | `/api/v1/resumes/{id}` | Get resume + parsed data | Bearer |
| DELETE | `/api/v1/resumes/{id}` | Delete resume | Bearer |
| PUT    | `/api/v1/resumes/{id}/activate` | Set as active resume | Bearer |
| GET    | `/api/v1/resumes/{id}/parse-status` | Poll parse status | Bearer |

### 7.4 Job Descriptions

| Method | Path | Description | Auth |
|---|---|---|---|
| POST   | `/api/v1/job-descriptions` | Save JD | Bearer |
| GET    | `/api/v1/job-descriptions` | List JDs | Bearer |
| GET    | `/api/v1/job-descriptions/{id}` | Get JD | Bearer |
| DELETE | `/api/v1/job-descriptions/{id}` | Delete JD | Bearer |

### 7.5 Interviews

| Method | Path | Description | Auth |
|---|---|---|---|
| POST | `/api/v1/interviews` | Create session | Bearer |
| GET  | `/api/v1/interviews/{id}` | Get session metadata | Bearer |
| POST | `/api/v1/interviews/{id}/start` | Transition to ACTIVE | Bearer |
| POST | `/api/v1/interviews/{id}/pause` | Pause session | Bearer |
| POST | `/api/v1/interviews/{id}/resume` | Resume session | Bearer |
| POST | `/api/v1/interviews/{id}/end` | End session | Bearer |
| GET  | `/api/v1/interviews/{id}/transcript` | Full transcript | Bearer |
| GET  | `/api/v1/interviews/{id}/questions` | Questions asked | Bearer |
| POST | `/api/v1/interviews/{id}/ws-token` | Issue WS JWT (5 min) | Bearer |

### 7.6 Reports

| Method | Path | Description | Auth |
|---|---|---|---|
| GET | `/api/v1/interviews/{id}/report` | Get report | Bearer |
| GET | `/api/v1/reports` | List all reports | Bearer |
| GET | `/api/v1/reports/{id}/pdf` | Download PDF | Bearer |

### 7.7 History

| Method | Path | Description | Auth |
|---|---|---|---|
| GET    | `/api/v1/history` | Paginated history | Bearer |
| GET    | `/api/v1/history/stats` | Aggregate stats | Bearer |
| DELETE | `/api/v1/history/{id}` | Delete record | Bearer |

### 7.8 WebSocket Endpoints

| Path | Description |
|---|---|
| `wss://api/.../ws/interview/{session_id}?token={ws_jwt}` | Main event bus |
| `wss://api/.../ws/audio/{session_id}?token={ws_jwt}` | Audio stream channel |

WS JWT is passed as a query parameter (browsers cannot set custom headers during WS handshake). Tokens are short-lived (5 min) and bound to `session_id` in claims.

### 7.9 Key Schemas

**POST `/api/v1/interviews` — Request**
```json
{
  "interview_type": "TECHNICAL",
  "difficulty": "ADAPTIVE",
  "resume_id": "uuid",
  "jd_id": "uuid",
  "config": {
    "max_questions": 12,
    "language": "en",
    "topic_weights": {
      "system_design": 0.4,
      "data_structures": 0.3,
      "behavioral": 0.3
    }
  }
}
```

**POST `/api/v1/interviews` — Response**
```json
{
  "session_id": "uuid",
  "status": "PENDING",
  "ws_url": "wss://api.example.com/ws/interview/uuid",
  "audio_ws_url": "wss://api.example.com/ws/audio/uuid",
  "created_at": "2026-07-05T10:00:00Z"
}
```

**Standard Error Response**
```json
{
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "No session with the given ID exists for this user.",
    "detail": null
  },
  "request_id": "uuid"
}
```

---

## 8. WebSocket Event Flow

### 8.1 Event Envelope

Every WebSocket message uses this consistent JSON structure:

```json
{
  "event":      "event_name",
  "session_id": "uuid",
  "timestamp":  "2026-07-05T10:00:00.123Z",
  "payload":    {}
}
```

### 8.2 Client → Server Events

| Event | Payload | Description |
|---|---|---|
| `session_ready` | `{}` | Client ready; server begins session |
| `audio_chunk` | `{ data: base64, seq: int, format: "pcm16" }` | Raw mic audio chunk |
| `audio_end` | `{ seq_total: int }` | User finished speaking |
| `text_input` | `{ text: string }` | Fallback text mode (accessibility) |
| `pause_session` | `{}` | Pause interview |
| `resume_session` | `{}` | Resume interview |
| `end_session` | `{}` | User ends early |
| `ping` | `{ ts: int }` | Keepalive |

### 8.3 Server → Client Events

| Event | Payload | Description |
|---|---|---|
| `session_started` | `{ question_no, total_questions }` | Session active; first question incoming |
| `transcript_partial` | `{ text, is_final: false }` | Live STT result (display in real-time) |
| `transcript_final` | `{ text, is_final: true }` | Final transcription |
| `thinking` | `{}` | LLM processing — show spinner |
| `audio_chunk` | `{ data: base64, seq: int, format: "mp3" }` | TTS audio to play |
| `audio_end` | `{ seq_total: int }` | Interviewer finished speaking |
| `question_text` | `{ question, question_no, type }` | Text for transcript overlay |
| `turn_end` | `{ turn_no: int }` | Full Q&A turn complete |
| `session_paused` | `{}` | Pause confirmed |
| `session_resumed` | `{}` | Resume confirmed |
| `interview_ending` | `{ reason: string }` | Wrap-up in progress |
| `report_ready` | `{ report_id: uuid }` | Report generated; poll REST API |
| `error` | `{ code, message, recoverable: bool }` | Error notification |
| `pong` | `{ ts, server_ts }` | Keepalive response |

### 8.4 Audio Binary Frame Format

```
+------------------+----------------------------------------------+
| Header (8 bytes) | PCM16 Audio Payload                          |
|  seq_no  (4B)   | 16 kHz mono, 16-bit signed little-endian     |
|  flags   (4B)   | chunk size: 160ms = 2560 bytes               |
+------------------+----------------------------------------------+
```

### 8.5 Connection Lifecycle

```
Client                              Server
  |                                    |
  |-- WS CONNECT /ws/interview/{id} -->|
  |<-- 101 Switching Protocols --------|
  |-- session_ready ------------------>|  validate JWT, load session state
  |<-- session_started ----------------|  initialize orchestrator
  |                                    |
  |<-- audio_chunk (x N) --------------|  interviewer asks first question
  |<-- audio_end ----------------------|
  |                                    |
  |-- audio_chunk (x N) -------------->|  user answers
  |-- audio_end ----------------------->|
  |<-- transcript_partial (x N) -------|  live STT
  |<-- transcript_final ---------------|
  |<-- thinking -----------------------|
  |<-- audio_chunk (x N) --------------|  AI follow-up / next question
  |<-- turn_end -----------------------|
  |                 [loop per turn]     |
  |<-- interview_ending ---------------|
  |<-- report_ready -------------------|
  |-- end_session -------------------->|
  |<-- WS CLOSE -----------------------|
```

---

## 9. Authentication Flow

### 9.1 Token Strategy

| Token | Algorithm | TTL | Notes |
|---|---|---|---|
| Access Token | JWT RS256 | 15 minutes | Stateless; stored in client memory |
| Refresh Token | Opaque UUID | 30 days | Stored as bcrypt hash in DB; blacklisted on rotation |
| WS Token | JWT RS256 | 5 minutes | Bound to session_id; single-use |
| Reset Token | Opaque UUID | 1 hour | Stored in DB; deleted on use |

### 9.2 JWT Claims

```json
{
  "sub":   "user_uuid",
  "email": "user@example.com",
  "jti":   "unique_token_id",
  "type":  "access",
  "iat":   1751723400,
  "exp":   1751724300
}
```

### 9.3 Login Flow

```
Client          Auth Service        Database        Redis
  |                  |                  |               |
  |-- POST /login -->|                  |               |
  |                  |-- SELECT user -->|               |
  |                  |<-- user row -----|               |
  |                  | verify bcrypt    |               |
  |                  |-- INSERT refresh_token -->|      |
  |                  |-- STORE refresh in blacklist --->|
  |<-- { access_token, refresh_token }               |
```

### 9.4 Token Refresh Flow

```
Client          Auth Service        Redis           Database
  |                  |                 |                |
  |-- POST /refresh->|                 |                |
  |  { refresh_token}|-- CHECK BL ---->|                |
  |                  |<-- not found ---|                |
  |                  |-- verify in DB ------------------->|
  |                  | issue new tokens                  |
  |                  |-- BLACKLIST old jti -->|           |
  |                  |-- UPDATE refresh_token ----------->|
  |<-- { new_access_token, new_refresh_token }
```

### 9.5 WebSocket Auth Flow

```
1. Client calls  POST /api/v1/interviews/{id}/ws-token  (Bearer access token)
2. Server validates access token, checks session ownership
3. Server issues 5-min WS JWT with session_id claim
4. Client opens  wss://api/.../ws/interview/{id}?token={ws_jwt}
5. Server WS middleware validates WS JWT before upgrade completes
6. If expired: client re-calls step 1 to get a fresh WS token
```

---

## 10. Interview Lifecycle

### 10.1 Session Status Flow

```
  SETUP (client-side config)
        |
        | POST /api/v1/interviews
        v
    PENDING
        |
        | POST /interviews/{id}/start
        v
     ACTIVE <---------------------+
        |                         |
        | pause()                 | resume()
        v                         |
     PAUSED -----------------------+
        |
        | max_questions reached OR end_session event
        v
  COMPLETING  (report generating async)
        |
        | report persisted
        v
  COMPLETED

  ACTIVE ----[unrecoverable error]----> FAILED
  ACTIVE ----[disconnect + TTL]-------> ABANDONED
```

### 10.2 Phase Details

**SETUP** (client only)
- User selects interview type, difficulty, optional resume and JD
- `POST /api/v1/interviews` → receives `session_id` and WS URLs

**PENDING** (server initialization, triggered by `/start`)
- Load and validate parsed resume/JD from Redis cache or DB
- Generate topic plan via LLM based on resume + JD + interview type
- Pre-generate opening question
- Pre-synthesize first TTS audio (warms pipeline, reduces first-turn latency)
- Write ACTIVE status to Redis and PostgreSQL

**ACTIVE** — Per-turn loop:
1. Server streams question audio → client plays
2. Client records mic audio → streams chunks to server
3. Faster-Whisper transcribes in real-time → partial + final events
4. MemoryManager stores user turn
5. DecisionEngine selects next action
6. PromptBuilder assembles LLM prompt
7. LLM streams response tokens
8. ScoringEngine scores previous answer asynchronously (does not block)
9. Edge TTS synthesizes response → streams audio back
10. `turn_end` emitted; turn counter incremented

**COMPLETING**
- Closing question asked
- FeedbackEngine triggered asynchronously
- ScoringEngine computes session aggregate
- Report persisted; `report_ready` event sent to client

**COMPLETED**
- Full transcript, scores, report available via REST
- Redis session TTL extended to 1 hour then evicted

### 10.3 Question Budget

```
Default SessionConfig:
  max_questions:      12
  opening_questions:  1    (always first)
  closing_questions:  1    (always last)
  followup_budget:    2    (max follow-ups per main question)

Available main questions = 12 - 1 - 1 = 10
```

### 10.4 Abandonment Detection

- WS disconnect without `end_session` → 60-second grace timer starts
- Reconnect within grace window → session resumes from last completed turn
- After grace timer expires → status → ABANDONED
- Sessions with ≥ 3 completed turns → partial report generated on abandonment

---

## 11. Conversation Memory Architecture

### 11.1 Design Goals

- **Completeness** — LLM must have enough context to generate relevant, non-repetitive follow-ups
- **Token efficiency** — Stay within LLM context window budget at all times
- **Speed** — Memory assembly must add < 50ms latency per turn
- **Durability** — Stored in Redis; survives server restarts and worker reassignments

### 11.2 Memory Layers

```
+-------------------------------------------------------------+
| Layer 1: Session Primer  (built once at session start)      |
|  - User name, target role                                   |
|  - Resume: top skills, last 2 roles, education level        |
|  - JD: required skills, seniority, top 3 responsibilities   |
|  - Interview type, difficulty, persona instructions         |
|  Token budget: ~800  |  Trim priority: NEVER                |
+-------------------------------------------------------------+
            | always included
+-------------------------------------------------------------+
| Layer 2: Rolling Transcript Window  (last 6 turns)          |
|  - Full Q&A text for the most recent N turns                |
|  - Oldest turn dropped as new turns arrive                  |
|  Token budget: ~1500  |  Trim priority: SECOND              |
+-------------------------------------------------------------+
            | always included
+-------------------------------------------------------------+
| Layer 3: Compressed Summary  (turns outside window)         |
|  - LLM-generated summary of turns before the rolling window |
|  - Regenerated every 3 turns that fall out of window        |
|  Token budget: ~400  |  Trim priority: FIRST                |
+-------------------------------------------------------------+
            | always included
+-------------------------------------------------------------+
| Layer 4: Score Signals  (metadata only, not text)           |
|  - Per-turn scores as numeric hints for Decision Engine     |
|  - Topics covered vs. not yet covered                       |
|  Token budget: ~200  |  Trim priority: THIRD                |
+-------------------------------------------------------------+
```

### 11.3 ConversationTurn Model

```
ConversationTurn:
  turn_no:         int
  question:        str
  question_type:   QuestionType   (OPENING|TECHNICAL|BEHAVIORAL|FOLLOWUP|CLOSING)
  answer:          str
  audio_duration:  float
  partial_score:   Optional[PartialScore]
  timestamp:       datetime
```

### 11.4 Context Window Assembly Algorithm

```
ContextWindowAssembler.build(session_id) -> str:

  1. Fetch session_primer from Redis
     (rebuild from DB if cache miss)

  2. Fetch all turns list from Redis

  3. IF len(turns) > WINDOW_SIZE (default 6):
       summary = fetch_summary_from_redis()
       IF summary is None OR turns_since_last_summary >= 3:
           summary = LLMProvider.generate(summarize_prompt(old_turns))
           cache summary in Redis

  4. recent_turns = turns[-WINDOW_SIZE:]

  5. score_signals = extract_score_signals(turns)

  6. Compose in order:
       system_instructions + primer + summary + recent_turns + score_signals + current_instruction

  7. IF total_token_count > MAX_TOKENS (3700):
       trim compressed_summary first
       then trim score_signals
       then trim oldest turn in window as last resort

  8. return assembled_string
```

### 11.5 Token Budget Table

| Component | Max Tokens | Trim Priority |
|---|---|---|
| System instructions + persona | 500 | Never |
| Session primer | 800 | Never |
| Compressed summary | 400 | First |
| Recent turns (6 turns) | 1500 | Second |
| Score signals | 200 | Third |
| Current turn instruction | 300 | Never |
| **Total** | **3700** | ~1300 tokens remain for LLM response |

---

## 12. Interview Orchestrator Architecture

### 12.1 Role

The Orchestrator is the central coordinator for an active interview session. It contains no I/O logic — it wires together the DecisionEngine, PromptBuilder, MemoryManager, ScoringEngine, and all providers into a coherent, stateful interview conversation.

### 12.2 Orchestrator State (stored in Redis per session)

```
OrchestratorState:
  session_id:           str
  session_config:       SessionConfig
  interview_type:       InterviewType
  persona:              PersonaConfig
  turn_count:           int
  main_question_count:  int
  followup_count:       int         # resets each new main question
  repeat_count:         int         # resets each new main question
  covered_topics:       Set[str]
  topic_plan:           List[Topic]
  current_difficulty:   DifficultyLevel
  current_question_id:  Optional[UUID]
  phase:                SessionPhase
```

### 12.3 Orchestrator Interface

```
InterviewOrchestrator:
  initialize(session_id, config)           -> None
  on_session_start()                       -> StreamingQuestion
  on_user_answer(session_id, transcript)   -> StreamingQuestion
  on_session_end(session_id)               -> None
  on_pause(session_id)                     -> None
  on_resume(session_id)                    -> StreamingQuestion
```

### 12.4 on_user_answer Execution Flow

```
on_user_answer(session_id, transcript):
  1.  Persist Answer via AnswerRepository
  2.  MemoryManager.add_user_turn(transcript)
  3.  action = DecisionEngine.decide(state, memory_context)
  4.  IF action == END_INTERVIEW:
          emit interview_ending event
          prompt = PromptBuilder.build_closing(context)
          trigger FeedbackEngine.generate_report_async(session_id)
  5.  ELIF action == ASK_FOLLOWUP:
          prompt = PromptBuilder.build_followup(context)
          state.followup_count += 1
  6.  ELIF action == NEXT_MAIN_QUESTION:
          select next topic from topic_plan
          prompt = PromptBuilder.build_next_question(context)
          state.main_question_count += 1
          state.followup_count = 0
  7.  ELIF action == REPEAT_QUESTION:
          prompt = PromptBuilder.build_repeat(context)
          state.repeat_count += 1
  8.  llm_stream = LLMProvider.stream_generate(prompt)
  9.  Collect full llm_text while streaming
  10. tts_stream = EdgeTTSAdapter.stream_synthesize(llm_stream)
  11. MemoryManager.add_assistant_turn(llm_text)
  12. ScoringEngine.score_async(answer, question, context)   [fire-and-forget]
  13. Update OrchestratorState in Redis
  14. return StreamingQuestion(tts_stream)
```

### 12.5 Persona System

Personas are YAML files — zero code changes required to add a new one.

```yaml
# config/personas/senior_engineer.yaml
id: senior_engineer
name: "Alex Chen"
voice_id: en-US-GuyNeural
communication_style: challenging
specialty:
  - system_design
  - distributed_systems
  - performance_engineering
warmup_style: brief
system_prompt_fragment: |
  You are Alex, a senior principal engineer with 15 years of experience.
  You probe deep into system design, scalability, and engineering tradeoffs.
  You challenge shallow answers by asking "Why?" and "What are the tradeoffs?".
  You respect honesty — "I don't know" is more valued than confident bluffing.
```

Client sends `persona_id` in the interview creation request. Orchestrator loads the YAML at initialization.

---

## 13. Decision Engine Architecture

### 13.1 Role

The Decision Engine reads the current conversation state and decides the next action the Orchestrator should take. It is the intelligence layer that makes the interview adaptive rather than linear.

### 13.2 Action Types

```
OrchestratorAction:
  ASK_FOLLOWUP           -- answer was shallow; probe deeper on same topic
  PIVOT_TOPIC            -- topic exhausted or followup budget used
  NEXT_MAIN_QUESTION     -- normal flow; move to next question in plan
  REPEAT_QUESTION        -- answer was off-topic or completely unclear
  OFFER_HINT             -- candidate stuck after 2 consecutive weak answers
  ASK_CLOSING_QUESTION   -- second-to-last turn; final wrap-up question
  END_INTERVIEW          -- question budget exhausted or user triggered end
```

### 13.3 Decision Tree

```
decide(state, memory_context) -> OrchestratorAction:

  1. IF turn_count >= max_questions:
         return END_INTERVIEW

  2. IF turn_count == max_questions - 1:
         return ASK_CLOSING_QUESTION

  3. IF last_score.relevance < 3.0:
         IF state.repeat_count < 1:
             return REPEAT_QUESTION
         ELSE:
             return PIVOT_TOPIC   # don't waste more turns on this topic

  4. IF last_score.depth < 4.0 AND state.followup_count < followup_budget:
         return ASK_FOLLOWUP

  5. IF state.followup_count >= followup_budget:
         return PIVOT_TOPIC

  6. IF current_topic.questions_asked >= topic_question_limit:
         return PIVOT_TOPIC

  7. DEFAULT:
         return NEXT_MAIN_QUESTION
```

### 13.4 Topic Planning

At session start, the LLM generates a weighted topic plan from resume + JD + interview type:

```json
{
  "topics": [
    { "name": "system_design",   "weight": 0.4, "status": "PENDING", "questions_asked": 0 },
    { "name": "data_structures", "weight": 0.3, "status": "PENDING", "questions_asked": 0 },
    { "name": "behavioral_star", "weight": 0.3, "status": "PENDING", "questions_asked": 0 }
  ]
}
```

`PIVOT_TOPIC` selects the highest-weight PENDING topic. When all topics are EXHAUSTED and budget remains, topics reset to PENDING for a second pass at lower depth.

### 13.5 Adaptive Difficulty Algorithm

```
When difficulty == ADAPTIVE (evaluated after every turn):

  WINDOW          = 3     # evaluate over last N turns
  THRESHOLD_UP    = 7.0   # avg above this for WINDOW turns -> level up
  THRESHOLD_DOWN  = 4.0   # avg below this for WINDOW turns -> level down

  recent_scores = [turn.score.overall for turn in turns[-WINDOW:]]

  IF len(recent_scores) >= WINDOW:
      avg = mean(recent_scores)
      IF avg > THRESHOLD_UP AND current_difficulty != HARD:
          current_difficulty = increase_one_level(current_difficulty)
          log: "Difficulty increased to {current_difficulty}"
      ELIF avg < THRESHOLD_DOWN AND current_difficulty != EASY:
          current_difficulty = decrease_one_level(current_difficulty)
          log: "Difficulty decreased to {current_difficulty}"

  current_difficulty is passed to PromptBuilder on every call.
```

---

## 14. Prompt Builder Architecture

### 14.1 Role

The Prompt Builder is the only component that knows about LLM prompt structure. All other components pass semantic parameters; the PromptBuilder turns them into text. This makes prompt iteration independent from business logic.

### 14.2 Template Files (Jinja2)

```
core/interview/prompts/
+-- system/
|   +-- base_system.j2              # Role definition, safety guardrails, output format rules
|   +-- technical_interviewer.j2    # Technical domain persona fragment
|   +-- hr_interviewer.j2           # HR persona fragment
|   +-- behavioral_interviewer.j2   # Behavioral/STAR persona fragment
+-- questions/
|   +-- opening_question.j2         # Warm welcome + first question
|   +-- next_main_question.j2       # Next topic question based on plan
|   +-- followup_question.j2        # Probing deeper on same topic
|   +-- repeat_question.j2          # Politely reask when answer was unclear
|   +-- closing_question.j2         # Wrap-up / "anything else to add?"
+-- scoring/
|   +-- score_answer.j2             # Rubric-based structured scoring prompt
+-- feedback/
    +-- generate_report.j2          # Full session report synthesis prompt
```

### 14.3 Prompt Assembly

```
PromptBuilder.build(request: PromptBuildRequest) -> str:

  1. Select system template:
       system = render(
           f"system/{interview_type}.j2",
           persona=persona_config,
           language=language
       )

  2. Assemble context block:
       context = ContextWindowAssembler.build(session_id)

  3. Select question instruction template based on action:
       instruction = render(
           f"questions/{action_to_template[action]}.j2",
           topic=current_topic,
           difficulty=current_difficulty,
           covered_topics=state.covered_topics,
           resume_highlights=primer.resume_highlights,
           jd_requirements=primer.jd_requirements,
           followup_count=state.followup_count
       )

  4. Final composition:
       return f"{system}\n\n{context}\n\n{instruction}"
```

### 14.4 Prompt Design Principles

- LLM output contains **only the next question** — no meta-commentary, no summaries mid-interview
- All user-supplied content (resume text, JD text, answer transcripts) wrapped in `<user_content>` delimiters to prevent prompt injection
- Scoring prompts use JSON output mode (Gemini) or explicit JSON schema instruction for structured, parseable responses
- Temperature: **0.7** for question generation (variety), **0.1** for scoring (deterministic), **0.2** for reports (accurate but natural)
- Every prompt includes a safety instruction: respond only within the interview context; do not discuss unrelated topics

---

## 15. Scoring Engine Architecture

### 15.1 Role

Evaluates each user answer against a multi-dimensional rubric. Runs **asynchronously** after every turn — the conversation never pauses waiting for scoring to complete.

### 15.2 Scoring Rubric

| Dimension | Weight | What It Measures |
|---|---|---|
| Relevance | 25% | Did the answer actually address the question asked? |
| Depth | 30% | Technical/conceptual detail, completeness, examples given |
| Clarity | 25% | Structure, articulation, ease of understanding |
| Confidence Tone | 20% | Conviction, ownership, and assurance in delivery |

### 15.3 Per-Turn Scoring Flow

```
ScoringEngine.score_async(answer, question, session_context):

  1. Build scoring prompt from score_answer.j2:
       - question text
       - answer transcript
       - rubric dimensions and weights
       - difficulty level (affects baseline expectations)
       - Request JSON output with reasoning

  2. LLMProvider.generate(scoring_prompt, LLMConfig(temperature=0.1))

  3. Parse structured JSON response:
       {
         "relevance":       8.5,
         "clarity":         7.0,
         "depth":           6.5,
         "confidence_tone": 7.5,
         "overall":         7.4,
         "reasoning": "The candidate correctly identified X but missed Y.
                       The explanation was clear but lacked a concrete example."
       }

  4. Persist Score record to database via ScoreRepository

  5. Update Redis: session:{id}:state  ->  latest_score = overall

  6. Emit domain event: AnswerScored(session_id, turn_no, score)
     DecisionEngine reads latest_score on the next turn
```

### 15.4 Session Aggregate Score

Computed when session ends, before FeedbackEngine runs:

```
SessionAggregate:
  per_dimension_avg:   { relevance: x, depth: x, clarity: x, confidence_tone: x }
  overall_avg:         weighted mean across all turns
  trend:               IMPROVING | DECLINING | STABLE
                       (linear regression over per-turn overall scores)
  highest_turn:        { turn_no, question_snippet, overall_score }
  lowest_turn:         { turn_no, question_snippet, overall_score }
  strong_topics:       [ topics where avg_score > 7.0 ]
  weak_topics:         [ topics where avg_score < 5.0 ]
  turns_scored:        int
  turns_pending:       int  (if any async scores hadn't resolved yet)
```

---

## 16. Feedback Engine Architecture

### 16.1 Role

Runs **after session completion** as an async background task. Synthesizes a complete, human-readable interview report by analyzing the full transcript and all scores together.

### 16.2 Report Generation Pipeline

```
FeedbackEngine.generate_report(session_id):

  1. Load all questions, answers, scores from DB (ordered by sequence_no)

  2. Load session context:
       - resume highlights, JD requirements, interview type, persona
       - session aggregate score from ScoringEngine

  3. Build report prompt from generate_report.j2:
       - Full Q&A transcript with per-turn scores
       - Aggregate score per dimension
       - Session config metadata
       - Instruction: produce structured JSON with specific schema

  4. LLMProvider.generate(report_prompt, LLMConfig(temperature=0.2))

  5. Parse JSON response:
       {
         "overall_score": 7.2,
         "summary": "The candidate demonstrated strong system design intuition...",
         "strengths": [
           "Clear communication with structured STAR answers",
           "Solid understanding of distributed systems fundamentals"
         ],
         "weaknesses": [
           "Limited depth on concurrency and thread safety",
           "No mention of observability or monitoring in system design"
         ],
         "improvement_plan": [
           {
             "area": "Concurrency",
             "suggestion": "Study Python asyncio and threading models",
             "resources": ["Python docs: asyncio", "Real Python: threading"]
           }
         ],
         "feedback_items": [
           {
             "dimension": "Technical Knowledge",
             "score": 7.5,
             "feedback": "Strong on fundamentals, gaps in advanced topics",
             "examples": ["Turn 3: correctly described CAP theorem"]
           }
         ]
       }

  6. Persist Report and FeedbackItems to database

  7. Trigger async PDF generation task

  8. Emit domain event: ReportReady(session_id, report_id)

  9. If client WS still connected: send report_ready event
     If client offline: send email notification (if enabled)
```

### 16.3 PDF Report Layout

```
Page 1 — Executive Summary
  Candidate name, date, interview type, persona
  Overall score as a gauge/dial visualization
  Radar chart: scores per dimension
  3-paragraph narrative summary

Page 2 — Question-by-Question Analysis
  For each turn:
    Question asked + type
    Answer excerpt (first 200 chars)
    Score breakdown table (relevance, depth, clarity, tone)
    Inline feedback from LLM

Page 3 — Strengths and Improvement Plan
  Bullet-point strengths with evidence quotes
  Prioritized improvement areas (HIGH/MEDIUM/LOW)
  Actionable suggestions with recommended resources

Page 4 — Full Transcript
  Complete verbatim Q&A with timestamps
```

---

## 17. Resume Parsing Flow

### 17.1 Upload and Parse Pipeline

```
Client           REST API          S3 Storage      Parse Worker       LLM
  |                 |                  |                 |               |
  |-- POST /resumes>|                  |                 |               |
  |  (multipart PDF)|-- upload -------->|                |               |
  |                 |<-- s3_url --------|                |               |
  |                 |-- INSERT resume (status=PENDING)   |               |
  |                 |-- enqueue task --------------------------->|        |
  |<-- 202 { id } --|                  |                 |               |
  |                 |                  |  extract text   |               |
  |                 |                  |  (pdfminer /    |               |
  |                 |                  |   python-docx)  |               |
  |                 |                  |-- parse prompt ----------------->|
  |                 |                  |<-- structured JSON --------------|
  |                 |                  |-- UPDATE resume (status=READY)   |
  |-- GET /resumes/ |                  |                 |               |
  |   {id}/parse-   |                  |                 |               |
  |   status ------>|                  |                 |               |
  |<-- { READY } ---|                  |                 |               |
```

### 17.2 Text Extraction Strategy

| File Type | Library | Notes |
|---|---|---|
| PDF (text layer) | `pdfminer.six` | Handles multi-column layouts |
| PDF (scanned/image) | `pymupdf` + `pytesseract` | OCR fallback if no text layer detected |
| DOCX | `python-docx` | Preserves paragraph and heading structure |

### 17.3 Parsed Resume Schema (stored in JSONB)

```json
{
  "personal": {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "phone": "+1-555-0100",
    "location": "San Francisco, CA",
    "linkedin": "linkedin.com/in/janedoe",
    "github": "github.com/janedoe"
  },
  "summary": "Experienced backend engineer with 6 years specializing in...",
  "skills": {
    "technical": ["Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes"],
    "soft": ["Leadership", "Mentoring", "Cross-functional collaboration"]
  },
  "experience": [
    {
      "title": "Senior Software Engineer",
      "company": "Tech Corp",
      "duration": "2021-2024",
      "years": 3,
      "highlights": [
        "Led migration from monolith to microservices serving 2M users",
        "Reduced p99 API latency by 40% through query optimization"
      ]
    }
  ],
  "education": [
    {
      "degree": "B.S. Computer Science",
      "institution": "State University",
      "year": 2018
    }
  ],
  "projects": [
    {
      "name": "Open Source Scheduler",
      "description": "Distributed task scheduler in Python",
      "url": "github.com/janedoe/scheduler"
    }
  ],
  "certifications": ["AWS Certified Solutions Architect – Associate"]
}
```

---

## 18. Job Description Parsing Flow

### 18.1 Input Modes

| Mode | Description |
|---|---|
| Raw text paste | User pastes JD text directly into a form field |
| File upload | PDF or DOCX version of JD |
| URL scrape (future) | Fetch and parse from LinkedIn, Indeed, or company careers page |

### 18.2 Parse Pipeline

Same worker infrastructure as resume parsing:
1. Extract text from file (or use raw text directly)
2. LLM call with JD parsing prompt requesting structured JSON
3. Persist to `job_descriptions.parsed_data` JSONB column

### 18.3 Parsed JD Schema (stored in JSONB)

```json
{
  "title": "Senior Backend Engineer",
  "company": "StartupXYZ",
  "seniority": "senior",
  "location": "Remote",
  "required_skills": ["Python", "FastAPI", "AWS", "PostgreSQL", "Redis"],
  "preferred_skills": ["Kubernetes", "Terraform", "Go"],
  "responsibilities": [
    "Design and implement scalable RESTful APIs",
    "Mentor junior engineers",
    "Drive architecture decisions"
  ],
  "qualifications": [
    "5+ years backend development experience",
    "BS in Computer Science or equivalent"
  ],
  "interview_topics": [
    "System Design",
    "Python internals",
    "AWS services",
    "Behavioral / Leadership"
  ],
  "cultural_values": ["ownership", "bias for action", "customer obsession"]
}
```

The `interview_topics` array is fed directly into the Orchestrator's topic planner to weight questions toward skills the target company cares about most.

---

## 19. Sequence Diagrams

### 19.1 Full Interview Session

```
Flutter        API Gateway    Interview WS    Orchestrator      LLM         STT        TTS
  |                |               |               |              |           |           |
  |--POST /interviews------------->|               |              |           |           |
  |<--{ session_id }---------------|               |              |           |           |
  |                |               |               |              |           |           |
  |--POST /start------------------>|               |              |           |           |
  |<--200 OK-----------------------|               |              |           |           |
  |                |               |               |              |           |           |
  |--WS CONNECT---------------------------->|      |              |           |           |
  |<--101---------------------------------------|   |              |           |           |
  |--session_ready-------------------------->|      |              |           |           |
  |                |               |--initialize()-->|             |           |           |
  |                |               |               |--topic plan-->|           |           |
  |                |               |               |<--topics------|           |           |
  |                |               |               |--opening Q--->|           |           |
  |                |               |               |<--Q text------|           |           |
  |                |               |               |-------------------------------------->|
  |                |               |               |<--audio stream----------------------|
  |<--session_started--------------|               |              |           |           |
  |<--audio_chunk (xN)-------------|               |              |           |           |
  |<--audio_end--------------------|               |              |           |           |
  |   [user hears question, speaks]|               |              |           |           |
  |--audio_chunk (xN)------------->|               |              |           |           |
  |--audio_end-------------------->|               |              |           |           |
  |                |               |--transcribe()--------------------------------->|     |
  |<--transcript_partial (xN)------|               |              |           |           |
  |<--transcript_final-------------|               |              |           |           |
  |                |               |--on_user_answer()-->|         |           |           |
  |<--thinking---------------------|               |              |           |           |
  |                |               |               |--score_async->| (bgnd)    |           |
  |                |               |               |--next prompt->|           |           |
  |                |               |               |<--token stream|           |           |
  |                |               |<--stream-------|              |           |           |
  |                |               |-------------------------------------->|   |           |
  |<--audio_chunk (xN)-------------|               |              |           |           |
  |<--turn_end---------------------|               |              |           |           |
  |         [loop until max_questions]             |              |           |           |
  |<--interview_ending-------------|               |              |           |           |
  |                |               |               |--gen report-->|           |           |
  |<--report_ready-----------------|               |              |           |           |
  |--end_session------------------>|               |              |           |           |
  |<--WS CLOSE---------------------|               |              |           |           |
```

### 19.2 Resume Upload and Parse

```
Flutter         REST API          S3            Parse Worker        LLM
  |                |               |                  |               |
  |--POST /resumes->|               |                  |               |
  |                |--upload------->|                  |               |
  |                |<--s3_url-------|                  |               |
  |                |--INSERT (PENDING)                 |               |
  |                |--enqueue task-------------------->|               |
  |<--202 { id }---|               |                  |--extract text  |
  |                |               |                  |--parse prompt->|
  |                |               |                  |<--JSON---------|
  |                |               |                  |--UPDATE (READY)|
  |--GET parse-status->|           |                  |               |
  |<--{ status: READY }|           |                  |               |
```

### 19.3 Token Refresh

```
Flutter          API             Redis          Database
  |               |                |               |
  |--POST /refresh->|               |               |
  |  {refresh_token}|--check BL---->|               |
  |               |<--not found----|               |
  |               |--verify token------------------->|
  |               |<--valid--------------------------|
  |               | issue new tokens                 |
  |               |--blacklist old jti-->|            |
  |               |--update refresh token------------>|
  |<--{ new tokens}|                |               |
```

### 19.4 Report Generation (Async)

```
Orchestrator    FeedbackEngine    Database         LLM           PDF Worker
  |                  |               |               |               |
  |--generate_async->|               |               |               |
  |                  |--load Q+A+scores->|            |               |
  |                  |<--full data-------|            |               |
  |                  |--report prompt--------------->|               |
  |                  |<--structured JSON-------------|               |
  |                  |--INSERT report+feedback_items->|              |
  |                  |--enqueue PDF task---------------------------->|
  |                  |                |               | generate PDF  |
  |                  |                |               |--UPDATE pdf_url->|
  |                  |--emit ReportReady event        |               |
```

---

## 20. State Diagrams

### 20.1 Interview Session States

```
          +-------------+
          |   PENDING   |
          +------+------+
                 | start()
          +------v------+
  +------->   ACTIVE    +-------+
  |       +------+------+       |
  |              |               | max_questions OR end_session
  | resume()  pause()            |
  |       +------v------+  +----v-------+
  |       |   PAUSED    |  | COMPLETING |
  |       +------+------+  +----+-------+
  +--------------|              |
                 |              | report ready
                 |         +----v-------+
                 |         | COMPLETED  |
                 |         +------------+
                 |
  ACTIVE ---[unrecoverable error]---> FAILED
  ACTIVE ---[disconnect + TTL]------> ABANDONED
```

### 20.2 WebSocket Client States

```
     IDLE
      | tap "Start Interview"
      v
  CONNECTING
      | 101 received
      v
  AUTHENTICATING
      | WS JWT validated
      v
    READY
      | session_started event received
      v
INTERVIEWER_SPEAKING <---------------------------------+
      | all audio chunks played; audio_end received   |
      v                                               |
  USER_SPEAKING                                       |
      | VAD silence OR user taps stop                 |
      v                                               |
  PROCESSING                                          |
      | thinking + audio_chunks + audio_end           |
      +-----------------------------------------------+
      |
      | report_ready received
      v
  COMPLETING
      | client fetches report via REST
      v
  COMPLETED
```

### 20.3 Resume Parsing States

```
  UPLOADED
      | extract text begins
      v
  EXTRACTING
      | text extracted
      v
  PARSING  (LLM structuring call)
      | JSON parsed and validated
      v
    READY

  EXTRACTING --[failure]--> FAILED
  PARSING    --[failure]--> FAILED
  Any state  --[user deletes]--> (deleted)
```

### 20.4 LLM Circuit Breaker States

```
    CLOSED  (normal operation)
      | 5 consecutive failures within 60s
      v
     OPEN   (all LLM calls rejected; fallback to library)
      | 60s recovery window passes
      v
  HALF-OPEN  (one probe request sent)
      | probe succeeds --> CLOSED
      | probe fails   --> OPEN (reset timer)
```

---

## 21. Error Handling Strategy

### 21.1 Error Categories

| Category | Examples | Response | Recovery |
|---|---|---|---|
| Validation | Invalid type, oversized file | HTTP 422 | Client fixes input |
| Auth | Expired token, invalid WS JWT | HTTP 401 | Client refreshes token |
| Forbidden | Accessing another user's data | HTTP 403 | None |
| Not Found | Unknown session_id | HTTP 404 | None |
| Conflict | Starting an active session | HTTP 409 | Client reads current state |
| Rate Limit | Too many requests | HTTP 429 + Retry-After | Client backs off |
| LLM Error | Timeout, quota exceeded | WS error (recoverable) | Retry + library fallback |
| STT Error | Transcription failure | WS error (recoverable) | Re-request audio |
| TTS Error | Synthesis failure | WS error (recoverable) | Send transcript text only |
| WS Disconnect | Network drop | Grace period | Client reconnects |
| Database | Pool exhausted | HTTP 503 | Circuit breaker |

### 21.2 WS Error Event

```json
{
  "event": "error",
  "session_id": "uuid",
  "timestamp": "2026-07-05T10:00:00Z",
  "payload": {
    "code":        "LLM_TIMEOUT",
    "message":     "AI service is slow. Retrying automatically...",
    "recoverable": true,
    "action":      "WAIT"
  }
}
```

### 21.3 LLM Fallback Strategy

```
LLM call fails:
  Retry 1 -- wait 1s
  Retry 2 -- wait 2s
  Retry 3 -- wait 4s
  All retries exhausted:
    IF action == QUESTION_GENERATION:
        pull next question from question_library table
        log: LLM_FALLBACK_TO_LIBRARY
    IF action == SCORING:
        mark score.status = PENDING
        enqueue for background retry in 5 min
        DO NOT block conversation turn
    IF action == REPORT_GENERATION:
        retry in 10 min via background queue
        notify user via email when ready

LLM down > 5 consecutive minutes:
    Circuit breaker OPEN
    New sessions: reject 503 + estimated_recovery_time
    Active sessions: continue with library questions
```

### 21.4 WebSocket Reconnect Flow

```
1. Client disconnects without end_session
2. Server starts 60-second grace timer; session stays ACTIVE in Redis
3. Client detects disconnect
4. Client calls POST /interviews/{id}/ws-token for fresh WS JWT
5. Client reconnects with same session_id + new token
6. Server finds session in Redis; restores OrchestratorState
7. Server resends last question (or prompts to continue)
8. Session resumes from last completed turn

If grace timer expires before reconnect:
  Status -> ABANDONED
  IF turns_completed >= 3: generate partial report async
  Redis TTL extended to 24h for debugging reference
```

### 21.5 Exception Hierarchy

```
AppBaseException
  +-- DomainException
  |   +-- InvalidSessionStateException
  |   +-- SessionNotFoundException
  |   +-- QuestionBudgetExhaustedException
  |   +-- ResumeParseException
  |   +-- UnauthorizedSessionAccessException
  +-- InfrastructureException
  |   +-- LLMProviderException
  |   |   +-- LLMTimeoutException
  |   |   +-- LLMQuotaExceededException
  |   |   +-- LLMInvalidResponseException
  |   +-- STTException
  |   +-- TTSException
  |   +-- StorageException
  |   +-- CacheException
  +-- AuthException
      +-- TokenExpiredException
      +-- InvalidTokenException
      +-- TokenRevokedException
```

---

## 22. Logging Strategy

### 22.1 Log Levels

| Level | When | Examples |
|---|---|---|
| DEBUG | Dev only, verbose | Context window content, token counts, raw prompts |
| INFO | Normal operations | Session started, turn completed, report generated |
| WARNING | Non-fatal anomalies | LLM retry, low STT confidence, client reconnect |
| ERROR | Failures needing attention | All LLM retries failed, DB write error |
| CRITICAL | Service-threatening | DB pool exhausted, Redis unreachable |

### 22.2 Structured Log Format (JSON Lines)

```json
{
  "timestamp":   "2026-07-05T10:00:00.123Z",
  "level":       "INFO",
  "service":     "interview-ws",
  "event":       "turn_completed",
  "session_id":  "uuid",
  "user_id":     "uuid",
  "turn_no":     3,
  "duration_ms": 1240,
  "latency": {
    "stt_ms":   320,
    "llm_ms":   800,
    "tts_ms":   120
  },
  "trace_id":    "uuid",
  "env":         "production"
}
```

**Sensitive data rules:**
- Never log transcript text at INFO or above in production
- Never log JWT values, passwords, or API keys at any level
- User answers logged at DEBUG only, with PII masking middleware enabled
- Audio data never logged

### 22.3 Key Metrics

| Metric | Type | Description |
|---|---|---|
| `stt_latency_ms` | Histogram | audio_end → transcript_final |
| `llm_first_token_ms` | Histogram | prompt sent → first token received |
| `tts_first_chunk_ms` | Histogram | text → first audio chunk |
| `turn_total_ms` | Histogram | Full end-to-end per-turn latency |
| `sessions_active` | Gauge | Currently open WebSocket sessions |
| `llm_retries_total` | Counter | Total LLM retry attempts |
| `llm_fallbacks_total` | Counter | Times question_library fallback triggered |
| `sessions_completed_total` | Counter | Successfully completed sessions |
| `sessions_failed_total` | Counter | FAILED + ABANDONED sessions |
| `report_generation_ms` | Histogram | Session end → report persisted |

### 22.4 Observability Stack

| Concern | Tool |
|---|---|
| Structured logging | `structlog` (Python) |
| Log aggregation | Grafana Loki (self-hosted) or Datadog |
| Metrics | Prometheus + Grafana dashboards |
| Distributed tracing | OpenTelemetry → Grafana Tempo or Jaeger |
| Error tracking | Sentry |
| Alerting | Grafana Alerting or PagerDuty |

Trace context (`trace_id`) propagates from HTTP request → WS events → async background tasks, enabling full end-to-end trace reconstruction across the STT → LLM → TTS pipeline.

---

## 23. Security Best Practices

### 23.1 Authentication and Token Security

- **RS256 JWT** — asymmetric signing; private key signs tokens, public key verifies; services can verify without the secret
- **Access token TTL: 15 minutes** — minimizes breach window; short enough to limit damage if stolen
- **Refresh tokens** stored as bcrypt hash in DB; raw value only ever in HTTP transport (never stored plain)
- **WS tokens** — 5-minute TTL, `session_id` bound in claims, single-use intent
- **Token revocation** — `jti` stored in Redis blacklist on logout/rotation; checked on every refresh
- **Auth rate limiting** — 5 failed attempts per 15 minutes per IP → exponential backoff response
- **Account lockout** — 10 failed logins within 30 minutes → 15-minute lockout

### 23.2 Input Validation

- All HTTP request bodies validated by **Pydantic V2** models before any business logic executes
- Audio chunk frames: max 64KB per frame; oversized frames dropped immediately
- Resume/JD files: MIME type validated server-side (not just file extension); max 10MB
- JD raw text: max 10,000 characters; answer transcripts: max 5,000 characters (prevents token exhaustion attacks)
- **Prompt injection protection**: all user-supplied content (resume, JD, answer text) wrapped in `<user_content>` XML delimiters in every LLM prompt — treated as data, never as instructions

### 23.3 Data Isolation

- Every DB query includes `WHERE user_id = :current_user_id` enforced in the repository layer
- Session ownership validated at WS connection time AND on every significant WS event
- `session_id` uses UUID v4 — cryptographically random, not sequential or guessable
- Resume files stored at `s3://bucket/users/{user_id}/resumes/{resume_id}/filename` — no predictable paths
- S3 files accessed only via **pre-signed URLs** with 15-minute expiry — never served directly

### 23.4 WebSocket Security

- WS upgrade **rejected** if token invalid, expired, or session_id mismatch
- All incoming WS events validated against known event schema; unknown events silently dropped
- Per-session rate limit: max 200 audio chunks per second
- Max continuous session duration: 90 minutes; server auto-terminates after timeout
- Max concurrent active sessions per user: 1 — prevents resource abuse
- DoS protection: binary audio frames validated for header structure and sequence order

### 23.5 LLM Security

- System prompts assembled **server-side only** — client cannot inject or override them
- LLM output treated as **plain text only** — never executed, interpreted, or rendered as code
- LLM API keys stored in secrets manager (AWS Secrets Manager or HashiCorp Vault) — never in source code or logs
- `max_output_tokens` enforced per call — prevents runaway generation consuming quota
- LLM responses sanitized before storing in DB (strip any embedded HTML/scripts)

### 23.6 Infrastructure Security

- All inter-service communication over **TLS 1.3**
- Database credentials managed in secrets manager; rotated quarterly
- Redis: password-protected, bound to internal VPC/network only, TLS in transit
- **Least-privilege IAM**: each service has only the permissions it needs (no wildcard policies)
- Container images: non-root user, read-only filesystem where possible
- Dependency scanning automated in CI (pip-audit for Python, Trivy for container images)
- Secrets never committed to source control (enforced via pre-commit hooks + git-secrets)

---

## 24. Scalability Strategy

### 24.1 Stateless REST Workers

FastAPI REST service is fully stateless. All session state lives in Redis and PostgreSQL. Any REST instance can handle any request — scale horizontally by adding containers behind the load balancer with zero coordination overhead.

### 24.2 WebSocket Scaling

WS connections are inherently stateful. Two approaches:

**Option A: Sticky Sessions** *(start here; good for < 10K concurrent sessions)*
- Load balancer routes all traffic for a `session_id` to the same WS worker
- Workers keep minimal in-memory cache; Redis is the authoritative state store
- Simplest to operate

**Option B: Redis Pub/Sub Fan-Out** *(for large scale)*
- Each WS worker subscribes to `channel:session:{id}` in Redis
- Any service (REST or background worker) publishes events to the channel
- The WS worker holding the connection receives events and forwards to client
- WS connections can migrate across workers on reconnect without state loss

Design the internal event bus using Redis Pub/Sub from day one — switching from Option A to B is then a deployment config change, not a refactor.

### 24.3 Independent STT Scaling

```
WS Workers               STT Workers              WS Workers
(receive audio)          (GPU-enabled)            (emit transcripts)
     |                        |                        |
     +--publish audio-------->+                        |
     |   Redis Stream         +--publish transcript--->+
     |   audio:session:{id}   |   Redis channel        |
                              |   transcript:session:{id}
```

1 GPU worker handles approximately 20 concurrent transcription streams.
Scale STT workers independently of WS and REST workers based on GPU utilization.

### 24.4 LLM Request Management

- Request queue with **priority tiers**: ACTIVE_TURN > SCORING > REPORT_GENERATION
- Self-hosted models (Ollama): run multiple instances behind an internal round-robin load balancer
- **Request coalescing**: batch multiple answer-scoring requests in a single LLM call during low-traffic periods
- **Circuit breaker** per provider: trip after 5 consecutive failures within 60s; recover after 60s probe

### 24.5 Database Scaling

| Concern | Solution |
|---|---|
| Write throughput | Single primary sufficient (not write-heavy) |
| Read throughput | Read replicas for history, report, and analytics queries |
| Connection count | PgBouncer in transaction mode (100 app conns → 10 DB conns) |
| Table growth | Partition `answers` and `scores` by `created_at` monthly after Year 1 |
| Cold data | Archive sessions > 1 year to S3 Parquet; query via Athena |

### 24.6 Capacity Estimates

| Metric | Estimate |
|---|---|
| Concurrent active sessions | 500 |
| Audio throughput | 500 × 2560B × 6 chunks/s ≈ 7.5 MB/s |
| LLM calls/hour | 500 sessions × 3 turns/min × 60 = 90,000 |
| DB writes/hour | ~90,000 answers + scores |
| Redis memory/session | ~200 KB |
| Redis total at 500 sessions | ~100 MB |

---

## 25. Deployment Architecture

### 25.1 Production Environment

```
+----------------------------------------------------------------------+
|  Production Environment                                              |
|                                                                      |
|  +----------------+   +-----------------+   +--------------------+  |
|  | Cloudflare     |   | Load Balancer   |   | CDN                |  |
|  | WAF + DDoS     +-->| nginx / AWS ALB +-->| Flutter web build  |  |
|  +----------------+   +--------+--------+   +--------------------+  |
|                                |                                     |
|               +----------------+------------------+                  |
|               |                |                  |                  |
|  +------------v------+  +------v---------+  +----v-----------+      |
|  | REST Service      |  | WS Service     |  | STT Worker     |      |
|  | FastAPI           |  | FastAPI WS     |  | Faster-Whisper |      |
|  | 2-4 replicas      |  | 2-4 replicas   |  | 1-2 GPU nodes  |      |
|  +------------+------+  +------+---------+  +----------------+      |
|               |                |                  |                  |
|               +----------------+------------------+                  |
|                                |                                     |
|               +----------------+------------------+                  |
|               |                |                  |                  |
|  +------------v---+  +---------v----+  +----------v---------+       |
|  | PostgreSQL 16  |  | Redis 7      |  | S3 / MinIO         |       |
|  | (RDS managed)  |  | (ElastiCache)|  | (object storage)   |       |
|  +----------------+  +--------------+  +--------------------+       |
+----------------------------------------------------------------------+
```

### 25.2 Docker Compose (Development)

```yaml
# Conceptual service relationships — not final implementation code

services:
  api:
    build: ./backend
    ports: ["8000:8000"]
    environment:
      LLM_PROVIDER: gemini
      STT_PROVIDER: faster_whisper
      TTS_PROVIDER: edge_tts
      DATABASE_URL: postgresql+asyncpg://user:pass@postgres/interviewdb
      REDIS_URL: redis://redis:6379
      STORAGE_PROVIDER: local
    depends_on: [postgres, redis, minio]

  stt_worker:
    build: ./backend
    command: python -m app.workers.stt_worker
    environment:
      WHISPER_MODEL_SIZE: medium
      WHISPER_DEVICE: cpu
      REDIS_URL: redis://redis:6379
    depends_on: [redis]

  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: interviewdb
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
    volumes: [postgres_data:/var/lib/postgresql/data]

  redis:
    image: redis:7-alpine

  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    ports: ["9000:9000", "9001:9001"]
    volumes: [minio_data:/data]

volumes:
  postgres_data:
  minio_data:
```

### 25.3 Environment Configuration

```bash
# Core
DATABASE_URL=postgresql+asyncpg://user:pass@host/db
REDIS_URL=redis://host:6379
SECRET_KEY_PRIVATE=-----BEGIN RSA PRIVATE KEY-----...
SECRET_KEY_PUBLIC=-----BEGIN PUBLIC KEY-----...

# LLM — change one variable to swap provider
LLM_PROVIDER=gemini          # gemini | openai | ollama
GEMINI_API_KEY=AIza...
GEMINI_MODEL=gemini-2.0-flash

# STT
STT_PROVIDER=faster_whisper
WHISPER_MODEL_SIZE=medium    # tiny | base | small | medium | large-v3
WHISPER_DEVICE=cuda          # cpu | cuda

# TTS
TTS_PROVIDER=edge_tts
EDGE_TTS_DEFAULT_VOICE=en-US-AriaNeural

# Storage
STORAGE_PROVIDER=s3          # s3 | local
S3_BUCKET=interview-platform-files
S3_REGION=us-east-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...

# Operational
MAX_CONCURRENT_SESSIONS=500
ENABLE_AUDIO_RECORDING=false
LOG_LEVEL=INFO
SENTRY_DSN=https://...
```

### 25.4 CI/CD Pipeline

```
Push to main:
  1. GitHub Actions triggered
  2. Run unit tests (pytest)
  3. Run integration tests (pytest + testcontainers)
  4. Security scan: bandit (Python) + trivy (Docker images)
  5. Build Docker images
  6. Push to container registry (ECR or GHCR)
  7. Deploy to staging environment (rolling update)
  8. Run smoke tests against staging
  9. Manual approval gate for production
  10. Rolling deploy to production (zero downtime)
  11. Post-deploy health checks
  12. Auto-rollback on health check failure
```

### 25.5 Health Check Endpoints

| Endpoint | Purpose | Access |
|---|---|---|
| `GET /health` | Status: ok \| degraded, version, uptime | Public |
| `GET /health/live` | Process alive — k8s liveness probe | Internal |
| `GET /health/ready` | DB + Redis reachable — k8s readiness probe | Internal |
| `GET /health/detailed` | Full per-component status breakdown | Internal only |

---

## 26. Future Features

### 26.1 Multiple AI Interviewer Personas

Already designed — extending requires only a new YAML file and avatar asset. No backend code changes.

```yaml
# config/personas/eng_manager.yaml
id: eng_manager
name: "Sarah Kim"
voice_id: en-US-JennyNeural
communication_style: conversational
specialty:
  - leadership
  - project_management
  - cross_functional_collaboration
system_prompt_fragment: |
  You are Sarah, an engineering manager at a growth-stage startup.
  You focus on leadership potential, communication style, and how
  candidates handle ambiguity, conflict, and team dynamics.
  You value concrete examples and STAR-structured answers.
  You ask "How did your team respond?" and "What would you do differently?"
```

Adding a persona = 1 YAML file + 1 avatar PNG. Persona appears in the app immediately.

### 26.2 Panel Interview (Phase 2)

Multiple personas take turns questioning the same candidate in one session:

```
PanelConfig:
  panelists:
    - { persona_id: hr_manager,       turn_weight: 0.3 }
    - { persona_id: senior_engineer,  turn_weight: 0.5 }
    - { persona_id: eng_manager,      turn_weight: 0.2 }
  handoff_strategy: ROUND_ROBIN | ADAPTIVE

PanelOrchestrator (extends InterviewOrchestrator):
  - TurnScheduler selects active persona each turn
  - Each persona uses its own voice_id and system_prompt_fragment
  - Handoff voiced: "I'll pass it over to Alex now..."
  - Scoring aggregated across all panelists

New DB table: panel_configs
New component: TurnScheduler
New component: PanelOrchestrator
```

### 26.3 Group Discussion Mode (Phase 3)

Multiple candidates share one session moderated by an AI:

```
GroupSessionConfig:
  topic: "Design a scalable notification system"
  max_candidates: 4
  duration_mins: 20
  moderator_persona: moderator

Architecture additions:
  group_sessions table: links multiple user_ids to one shared session_id
  GroupOrchestrator: multi-participant turn management
  ParticipationTracker: speaking time ratio per candidate
  AI moderator broadcasts audio to all connected clients
  Per-candidate scoring: participation ratio + contribution quality
```

### 26.4 Full Roadmap

| Feature | Phase | Complexity |
|---|---|---|
| Multiple personas (YAML config) | 1 | Low |
| Mobile app (Flutter already supports) | 1 | Low |
| Interview scheduling + reminders | 1 | Low |
| Panel interviews | 2 | Medium |
| Multilingual support (Hindi, Spanish, etc.) | 2 | Medium |
| LinkedIn profile import | 2 | Medium |
| Company-specific question banks | 2 | Medium |
| Analytics dashboard (trends across sessions) | 2 | Medium |
| Mock coding interview (embedded code editor) | 2 | High |
| Group discussion mode | 3 | High |
| Real interviewer benchmark comparison | 3 | High |

---

---

## Appendix A: Technology Stack Summary

| Layer | Technology | Version | Rationale |
|---|---|---|---|
| Frontend | Flutter | 3.x | Single codebase web + mobile; strong audio and WS support |
| Backend framework | FastAPI | 0.115+ | Async-native, auto OpenAPI docs, excellent WS support |
| Language | Python | 3.12 | Async ecosystem maturity, best AI/ML library availability |
| Primary DB | PostgreSQL | 16 | ACID, JSONB flexibility, asyncpg async driver |
| Cache / Session | Redis | 7 | Sub-ms latency, native Pub/Sub, Streams for task queue |
| File storage | S3 / MinIO | latest | Scalable, CDN-compatible, presigned URL security model |
| LLM (initial) | Gemini 2.0 Flash | latest | Fast, cost-effective, streaming + JSON mode support |
| LLM (self-hosted) | Ollama (Qwen/Llama/Mistral) | latest | On-premise data privacy, zero API cost |
| STT | Faster-Whisper | latest | Best open-source latency/accuracy; CUDA GPU acceleration |
| TTS | Microsoft Edge TTS | latest | Neural quality voices, free tier, streaming, no API key needed |
| Auth | JWT RS256 + refresh tokens | — | Asymmetric signing; multiple services verify without secret |
| ORM | SQLAlchemy 2.x async | 2.x | Async session support, type safety, Alembic migrations |
| Task queue | Redis Streams (+ Celery optional) | — | Async scoring and report generation workers |
| Prompt templates | Jinja2 | 3.x | Non-engineers can iterate on prompts without code changes |
| Containerization | Docker + Docker Compose | latest | Reproducible dev and production environments |
| Observability | OpenTelemetry + Grafana stack | — | Distributed tracing, metrics dashboards, log aggregation |
| CI/CD | GitHub Actions | — | Automated test, security scan, and deploy pipeline |

---

## Appendix B: Design Decision Log

| Decision | Options Considered | Choice | Rationale |
|---|---|---|---|
| LLM coupling | Direct Gemini SDK calls vs. Provider interface | Provider interface | Change provider via single env var, zero code changes |
| Session transport | HTTP polling vs. SSE vs. WebSocket | WebSocket | Bidirectional; lowest per-chunk overhead; needed for audio |
| Session state | In-memory (per worker) vs. Redis | Redis | Survives restarts; enables horizontal WS scaling |
| STT placement | In-process with WS vs. separate worker | Separate worker | GPU isolation; independent scaling; no WS thread blocking |
| Score timing | Synchronous (blocks turn) vs. async | Async fire-and-forget | Scoring adds 500-1000ms; conversation must not stall |
| Report generation | Sync on session end vs. async background | Async background | Takes 3-5s; client notified via WS event or email |
| JWT signing | HS256 symmetric vs. RS256 asymmetric | RS256 | Services verify tokens without sharing the signing secret |
| Primary database | MongoDB vs. PostgreSQL | PostgreSQL | ACID for scores/reports; JSONB for flexible metadata |
| Prompt templates | Hardcoded strings vs. Jinja2 files | Jinja2 files | Prompt iteration without code deploys |
| Persona config | Database records vs. YAML files | YAML files | Version-controlled; no DB migration to add a persona |
| Audio channel | Same WS as events vs. separate WS | Separate WS | Isolates high-bandwidth binary frames from control events |
| WS auth method | Custom header vs. query param JWT | Query param JWT | Browsers cannot set custom headers during WS upgrade |

---

*End of Software Design Specification — Version 1.0.0*

*Next: Begin Phase 1 implementation — scaffold the backend project, implement the port interfaces, and wire up the LLM Provider abstraction layer with the Gemini adapter.*
