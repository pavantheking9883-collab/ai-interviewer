# Quick Reference Guide

## 🚀 Common Commands

### Development

```bash
# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# With custom port
uvicorn app.main:app --reload --port 8001

# Run tests
pytest tests/ -v

# Run tests with coverage
pytest tests/ -v --cov=app --cov-report=html

# Run only smoke tests
pytest tests/test_scaffold.py -v
```

### Code Quality

```bash
# Lint code
ruff check app/ tests/

# Format code
ruff format app/ tests/

# Type check
mypy app/

# Run all checks
ruff check app/ tests/ && ruff format app/ tests/ && mypy app/
```

### Docker

```bash
# Build image
docker build -t ai-interview-backend:latest .

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
docker-compose logs -f api

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Rebuild and restart
docker-compose up -d --build
```

## 📁 Key Files

| File | Purpose |
|------|---------|
| `app/main.py` | FastAPI application entry point |
| `app/config.py` | Centralized configuration |
| `app/dependencies.py` | Dependency injection container |
| `app/domain/entities.py` | Domain entities |
| `app/domain/value_objects.py` | Value objects (enums) |
| `app/ports/` | Port interfaces (abstractions) |
| `app/adapters/` | Adapter implementations |
| `app/core/` | Business logic orchestration |
| `app/api/v1/routers/` | API endpoints |
| `pyproject.toml` | Dependencies & tool config |
| `.env` | Environment variables |

## 🔗 Important URLs

| URL | Description |
|-----|-------------|
| http://localhost:8000 | API root |
| http://localhost:8000/health | Health check |
| http://localhost:8000/docs | Swagger UI (Interactive API docs) |
| http://localhost:8000/redoc | ReDoc (Alternative API docs) |

## 🎯 Architecture Layers

```
┌─────────────────────────────────────────┐
│              API Layer                  │  FastAPI routes, WebSocket
│           (app/api/)                    │
├─────────────────────────────────────────┤
│         Infrastructure Layer            │  Database, Redis, External
│      (app/infrastructure/)              │
├─────────────────────────────────────────┤
│           Adapter Layer                 │  LLM, STT, TTS, Storage
│         (app/adapters/)                 │  Cache, Events
├─────────────────────────────────────────┤
│            Core Layer                   │  Business Logic
│           (app/core/)                   │  Orchestration
├─────────────────────────────────────────┤
│            Port Layer                   │  Abstractions
│           (app/ports/)                  │  Interfaces
├─────────────────────────────────────────┤
│           Domain Layer                  │  Entities, Value Objects
│          (app/domain/)                  │  Pure Business Logic
└─────────────────────────────────────────┘
```

## 🔧 Configuration

### Key Environment Variables

```bash
# Application
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_dev

# Redis
REDIS_URL=redis://localhost:6379/0

# LLM
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your-key-here

# STT
STT_PROVIDER=faster-whisper
WHISPER_MODEL=base

# TTS
TTS_PROVIDER=edge-tts
TTS_VOICE=en-US-JennyNeural
```

See `.env.example` for complete list (96 settings).

## 🧩 Adding New Components

### Add a New Domain Entity

1. Define in `app/domain/entities.py`
2. Add database model in `app/infrastructure/database/models/` (Phase 3)
3. Add repository interface in `app/infrastructure/repositories/` (Phase 3)

### Add a New Port (Abstraction)

1. Create interface in `app/ports/`
2. Create factory in `app/adapters/`
3. Implement concrete adapters
4. Register in `app/dependencies.py`

### Add a New API Endpoint

1. Create router in `app/api/v1/routers/`
2. Register router in `app/main.py`
3. Add dependency injection if needed
4. Write tests in `tests/integration/`

### Add a New Configuration

1. Add field to `Settings` class in `app/config.py`
2. Add to `.env.example` with description
3. Use via dependency injection: `settings: Settings = Depends(get_settings)`

## 🧪 Testing

### Test Structure

```
tests/
├── unit/              # Isolated unit tests
├── integration/       # API integration tests
├── e2e/              # End-to-end tests
├── conftest.py       # Pytest fixtures
└── test_scaffold.py  # Smoke tests
```

### Running Specific Tests

```bash
# All tests
pytest tests/ -v

# Unit tests only
pytest tests/unit/ -v

# Integration tests only
pytest tests/integration/ -v

# E2E tests only
pytest tests/e2e/ -v

# Specific file
pytest tests/test_scaffold.py -v

# Specific test
pytest tests/test_scaffold.py::test_domain_entities_import -v

# With markers
pytest -m unit -v
pytest -m integration -v
pytest -m e2e -v
pytest -m slow -v
```

## 📊 Code Quality Targets

| Metric | Target |
|--------|--------|
| Test Coverage | ≥ 80% |
| Type Coverage | 100% |
| Linting Issues | 0 |
| Cyclomatic Complexity | ≤ 10 per function |

## 🐛 Common Issues

### Import Errors

```bash
# Reinstall in editable mode
uv pip install -e ".[dev]"
```

### Port Already in Use

```bash
# Find process using port 8000
# Windows
netstat -ano | findstr :8000

# Linux/Mac
lsof -i :8000

# Use different port
uvicorn app.main:app --reload --port 8001
```

### Database Connection Issues

```bash
# Check PostgreSQL is running
docker-compose ps

# View database logs
docker-compose logs db

# Restart database
docker-compose restart db
```

### Redis Connection Issues

```bash
# Check Redis is running
docker-compose ps

# Test Redis connection
docker-compose exec redis redis-cli ping

# Restart Redis
docker-compose restart redis
```

## 📚 Documentation

| Document | Location |
|----------|----------|
| Project Overview | `README.md` |
| Installation Guide | `INSTALLATION.md` |
| Phase 0+1 Summary | `PHASE_0_1_SUMMARY.md` |
| System Design Spec | `../SDS.md` |
| Implementation Plan | `../EIP.md` |
| Quick Reference | `QUICK_REFERENCE.md` (this file) |

## 🎓 Key Concepts

### Clean Architecture Rules

1. **Dependency Rule**: Dependencies point inward only
2. **Domain Isolation**: Domain layer has zero external dependencies
3. **Abstraction**: All external services behind port interfaces
4. **Inversion**: Outer layers depend on inner abstractions

### Dependency Injection Pattern

```python
# Port interface
class LLMProvider(Protocol):
    async def generate(self, prompt: str) -> str: ...

# Concrete adapter
class GeminiAdapter(LLMProvider):
    async def generate(self, prompt: str) -> str:
        # Implementation
        pass

# Factory
def create_llm_provider(provider: str) -> LLMProvider:
    if provider == "gemini":
        return GeminiAdapter()
    # ...

# FastAPI dependency
def get_llm_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    return create_llm_provider(settings.llm_provider)

# Usage in endpoint
@router.post("/generate")
async def generate(
    prompt: str,
    llm: LLMProvider = Depends(get_llm_provider)
):
    response = await llm.generate(prompt)
    return {"response": response}
```

## 🔐 Security Checklist

- [ ] Never commit `.env` files
- [ ] Use environment variables for secrets
- [ ] Validate all inputs with Pydantic
- [ ] Use parameterized queries (SQLAlchemy ORM)
- [ ] Enable CORS only for trusted origins
- [ ] Implement rate limiting (Phase 2+)
- [ ] Use JWT for authentication (Phase 2+)
- [ ] Hash passwords with bcrypt (Phase 2+)
- [ ] Sanitize file uploads (Phase 17+)
- [ ] Log security events

## 📦 Dependencies Summary

### Production

- **fastapi**: Web framework
- **uvicorn**: ASGI server
- **sqlalchemy**: Async ORM
- **redis**: Caching & message queue
- **pydantic**: Data validation
- **structlog**: Structured logging
- **google-generativeai**: Gemini LLM
- **faster-whisper**: Speech-to-Text
- **edge-tts**: Text-to-Speech
- **webrtcvad**: Voice Activity Detection

### Development

- **pytest**: Testing
- **pytest-asyncio**: Async test support
- **pytest-cov**: Coverage reporting
- **ruff**: Linting & formatting
- **mypy**: Type checking

## 🎯 Performance Budgets

| Component | Target Latency |
|-----------|----------------|
| VAD | ≤ 50ms |
| STT (first partial) | ≤ 500ms |
| STT (final) | ≤ 1s |
| LLM (first token) | ≤ 700ms |
| LLM (complete) | ≤ 2s |
| TTS (first chunk) | ≤ 300ms |
| TTS (complete) | ≤ 1s |
| **End-to-End** | **≤ 2.5s** |

## 🚦 Next Steps

1. **Install Python 3.11+** (if not already installed)
2. **Install dependencies**: `uv pip install -e ".[dev]"`
3. **Create `.env`**: `cp .env.example .env`
4. **Run smoke tests**: `pytest tests/test_scaffold.py -v`
5. **Start dev server**: `uvicorn app.main:app --reload`
6. **Test health check**: `curl http://localhost:8000/health`
7. **View API docs**: http://localhost:8000/docs
8. **Review Phase 2** in `../EIP.md`

## 💡 Tips

- Use API docs (`/docs`) for interactive testing
- Check logs for correlation IDs to trace requests
- Use Redis for caching in production (in-memory for dev)
- Run type checking frequently: `mypy app/`
- Format before committing: `ruff format app/ tests/`
- Write tests before implementation (TDD)
- Keep domain logic pure (no framework dependencies)
- Use factories for all adapters (easy provider switching)

---

**Phase**: 0+1 (Complete)  
**Status**: ✅ Ready for Phase 2  
**Last Updated**: January 2025
