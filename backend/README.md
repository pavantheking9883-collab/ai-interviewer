# AI Interview Platform — Backend

A production-ready, real-time voice-to-voice AI interview preparation platform.  
Built on Clean Architecture with a fully decoupled LLM abstraction layer.

---

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- (Optional) NVIDIA GPU for faster STT inference

### Local Development

```bash
# 1. Clone the repo and navigate to backend
cd "ai interviewer/backend"

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# 4. Copy and configure environment
copy .env.example .env
# Edit .env with your values (see Configuration section below)

# 5. Start PostgreSQL and Redis (Docker Compose)
docker-compose up -d db redis

# 6. Run database migrations
alembic upgrade head

# 7. Start the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **REST API:** http://localhost:8000
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health check:** http://localhost:8000/v1/health

---

## Configuration

Copy `.env.example` to `.env` and fill in the required values:

```bash
# ── Required ──────────────────────────────────────────────────────────
DATABASE_URL=postgresql+asyncpg://interview_user:interview_pass@localhost:5432/interview_db
REDIS_URL=redis://localhost:6379/0
GEMINI_API_KEY=your_gemini_api_key_here
SECRET_KEY=your_secret_key_here

# ── JWT (generate keys with: python scripts/generate_jwt_keys.py) ──────
JWT_PRIVATE_KEY_PATH=./secrets/jwt_private.pem
JWT_PUBLIC_KEY_PATH=./secrets/jwt_public.pem

# ── Optional ───────────────────────────────────────────────────────────
ENVIRONMENT=dev
DEBUG=false
WHISPER_MODEL_SIZE=base          # tiny|base|small|medium|large-v3
WHISPER_DEVICE=auto              # cpu|cuda|auto
```

All configuration options are documented in `app/config.py`.

---

## Architecture

This project follows **Clean Architecture** with strict layer isolation:

```
┌───────────────────────────────────────────────────┐
│  API Layer (FastAPI routes, WebSocket handlers)    │
├───────────────────────────────────────────────────┤
│  Core Layer (Orchestrator, Engines, Services)      │
├───────────────────────────────────────────────────┤
│  Domain Layer (Entities, Interfaces — pure Python) │
├───────────────────────────────────────────────────┤
│  Infrastructure Layer (DB, Redis, LLM, STT, TTS)  │
└───────────────────────────────────────────────────┘
```

**Key principle:** The LLM is never tightly coupled to the application. All LLM calls go through `ILLMProvider`. Switching from Gemini to Qwen/Llama/Mistral requires only a new adapter in `app/infrastructure/llm/` — no changes to business logic.

See `docs/ARCHITECTURE_FREEZE.md` for the full frozen architecture contract.

---

## Project Structure

```
backend/
├── app/
│   ├── main.py               # FastAPI app factory + lifespan
│   ├── config.py             # Pydantic Settings (all config here)
│   ├── dependencies.py       # Dependency injection container
│   ├── domain/               # Pure Python — entities, interfaces, exceptions
│   ├── core/                 # Business logic — orchestrator, engines, services
│   ├── infrastructure/       # Concrete adapters — DB, Redis, LLM, STT, TTS
│   ├── api/v1/               # FastAPI routers, WebSocket handlers, schemas
│   └── shared/               # Cross-cutting — telemetry, events, utils
├── tests/
│   ├── unit/                 # Isolated unit tests (no I/O)
│   ├── integration/          # Integration tests (requires DB + Redis)
│   └── performance/          # Budget-enforced performance tests
├── scripts/
│   ├── validate_architecture.py    # Automated layer dependency check
│   ├── check_performance_budget.py # Budget consistency check
│   └── run_production_checks.sh   # Full pre-production gate
├── docs/
│   ├── architecture/ADRs/    # 12 Architecture Decision Records
│   ├── performance/          # Performance budgets
│   ├── standards/            # API, WebSocket, Logging, Security standards
│   ├── deployment/           # CI/CD and scalability docs
│   ├── ENGINEERING_READINESS_REPORT.md
│   ├── PRODUCTION_READINESS_CHECKLIST.md
│   └── ARCHITECTURE_FREEZE.md
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
└── alembic.ini
```

---

## Development Commands

### Run Tests

```bash
# Unit tests with coverage
pytest tests/unit/ --cov=app --cov-report=term -v

# Integration tests (requires DB + Redis running)
pytest tests/integration/ -v

# Performance tests with budget enforcement
pytest tests/performance/ --budget-enforcement -v

# All tests
pytest -v
```

### Code Quality

```bash
# Lint
ruff check app/ tests/

# Format check
black --check app/ tests/

# Auto-format
black app/ tests/

# Type check
mypy app/

# Security scan
bandit -r app/
safety check
```

### Architecture Validation

```bash
# Check layer dependencies
python scripts/validate_architecture.py

# Check performance budget consistency
python scripts/check_performance_budget.py

# Full pre-production gate
bash scripts/run_production_checks.sh
```

### Database

```bash
# Apply all migrations
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "add_new_table"

# Rollback one migration
alembic downgrade -1

# Show current revision
alembic current

# Show migration history
alembic history --verbose
```

---

## API Overview

### Base URL

```
http://localhost:8000/v1
```

### Authentication

All endpoints (except health and auth) require a JWT bearer token:

```http
Authorization: Bearer <access_token>
```

### Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/v1/health` | Public health check |
| `GET` | `/v1/health/readiness` | Kubernetes readiness probe |
| `POST` | `/v1/auth/register` | Register user |
| `POST` | `/v1/auth/login` | Login → access + refresh token |
| `POST` | `/v1/sessions` | Create interview session |
| `POST` | `/v1/sessions/{id}/start` | Start interview |
| `WS` | `/v1/ws/session/{id}` | Real-time voice WebSocket |
| `GET` | `/v1/sessions/{id}/report` | Get session report |
| `GET` | `/metrics` | Prometheus metrics |

Full API documentation: http://localhost:8000/docs

---

## Voice Interview Flow

```
Client                          Backend                         Services
  │                                │                               │
  │── POST /v1/sessions ──────────▶│                               │
  │◀─ {session_id} ───────────────│                               │
  │                                │                               │
  │── WS /v1/ws/session/{id} ─────▶│                               │
  │◀─ connection_established ──────│                               │
  │◀─ session_started ─────────────│                               │
  │◀─ ai_turn_start ───────────────│                               │
  │◀─ [audio binary stream] ───────│───── Edge TTS ───────────────▶│
  │◀─ ai_turn_end ─────────────────│                               │
  │                                │                               │
  │── [audio binary stream] ───────▶│                               │
  │                                │───── WebRTC VAD ─────────────▶│
  │                                │◀─ speech detected ────────────│
  │◀─ vad_speech_detected ─────────│                               │
  │                                │                               │
  │── [audio binary stream] ───────▶│                               │
  │                                │───── Faster-Whisper STT ─────▶│
  │                                │◀─ transcript ─────────────────│
  │◀─ transcription_final ─────────│                               │
  │◀─ user_turn_processing ────────│                               │
  │                                │───── Gemini (via ILLMProvider)▶│
  │                                │◀─ next question ──────────────│
  │◀─ ai_turn_start (repeat) ──────│                               │
```

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Web Framework | FastAPI 0.104 |
| ASGI Server | Uvicorn |
| Database | PostgreSQL 15 + SQLAlchemy 2 |
| Migrations | Alembic |
| Cache / Session | Redis 7 |
| STT | Faster-Whisper (local GPU/CPU) |
| TTS | Microsoft Edge TTS |
| LLM | Gemini 1.5 Pro (via ILLMProvider abstraction) |
| Auth | JWT RS256 (python-jose) |
| Config | Pydantic Settings v2 |
| Logging | Structlog (JSON in production) |
| Metrics | Prometheus Client |
| Tracing | OpenTelemetry |
| Container | Docker + AWS ECS Fargate |
| CI/CD | GitHub Actions |

---

## Environment-Specific Notes

### Development

- SQLite can be used instead of PostgreSQL for quick local testing (not recommended for full feature testing)
- Set `DEBUG=true` and `ENVIRONMENT=dev` for coloured console logs
- `WHISPER_MODEL_SIZE=tiny` to reduce memory usage locally

### Staging

- Uses the same Docker image as production
- Separate database and Redis instances
- Feature flags may differ from production (see `.env.staging`)

### Production

- All secrets stored in AWS Secrets Manager
- Multi-AZ RDS PostgreSQL
- ElastiCache Redis cluster
- Auto-scaling ECS Fargate
- Blue-green deployments via GitHub Actions

---

## Key Design Decisions

All architectural decisions are documented as ADRs in `docs/architecture/ADRs/`:

| ADR | Decision |
|-----|---------|
| ADR-0001 | Clean Architecture |
| ADR-0002 | FastAPI framework |
| ADR-0003 | WebSocket for real-time voice |
| ADR-0004 | Streaming voice pipeline design |
| ADR-0005 | Faster-Whisper for STT |
| ADR-0006 | Microsoft Edge TTS |
| ADR-0007 | **LLM provider abstraction (ILLMProvider)** |
| ADR-0008 | Redis for session state |
| ADR-0009 | In-process event bus |
| ADR-0010 | Context enrichment layer |
| ADR-0011 | PostgreSQL as primary database |
| ADR-0012 | JWT RS256 authentication |

---

## Contributing

1. Create a feature branch from `develop`: `git checkout -b feature/your-feature`
2. Write tests alongside your code (TDD preferred)
3. Run the full quality suite: `bash scripts/run_production_checks.sh`
4. Open a pull request to `develop` (requires 1 approval)
5. Staging deployment happens automatically on merge to `develop`
6. Production deployment requires manual approval (2 approvers)

### Before Opening a PR

```bash
# Must all pass:
python scripts/validate_architecture.py
ruff check app/ tests/
black --check app/ tests/
mypy app/
pytest tests/unit/ --cov=app --cov-fail-under=80
```

---

## Documentation

| Document | Location | Description |
|----------|----------|-------------|
| Architecture Freeze | `docs/ARCHITECTURE_FREEZE.md` | Frozen interfaces, folder structure, layer rules |
| Engineering Readiness | `docs/ENGINEERING_READINESS_REPORT.md` | 90/100 readiness score breakdown |
| Production Checklist | `docs/PRODUCTION_READINESS_CHECKLIST.md` | 150+ pre-production checks |
| Performance Budgets | `docs/performance/PERFORMANCE_BUDGET.md` | Latency targets per component |
| Observability | `docs/observability/OBSERVABILITY_ARCHITECTURE.md` | 52 metrics, tracing, logging |
| Security | `docs/standards/SECURITY_HARDENING.md` | Auth, RBAC, rate limiting, encryption |
| API Standards | `docs/standards/API_STANDARDS.md` | REST conventions, error codes |
| WebSocket Standards | `docs/standards/WEBSOCKET_STANDARDS.md` | Event schema, state machine |
| CI/CD | `docs/deployment/CI_CD_READINESS.md` | 5-stage pipeline, blue-green deploy |
| Scalability | `docs/deployment/SCALABILITY_ARCHITECTURE.md` | Auto-scaling, DR, cost optimization |

---

## License

Proprietary — All rights reserved.
