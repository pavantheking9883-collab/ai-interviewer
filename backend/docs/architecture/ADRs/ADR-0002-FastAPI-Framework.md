# ADR-0002: FastAPI as Web Framework

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team  

## Context

We need a Python web framework that natively supports:
- Async I/O for thousands of concurrent WebSocket sessions
- Bidirectional WebSocket connections for real-time voice streaming
- Automatic OpenAPI documentation generation
- Pydantic-based request/response validation
- Dependency injection for Clean Architecture compliance
- High throughput for audio binary frames

## Decision

Use **FastAPI 0.115+** as the primary web framework.

## Rationale

| Requirement | FastAPI | Django | Flask | aiohttp |
|---|---|---|---|---|
| Native async/await | ✅ First-class | ⚠️ ASGI add-on | ⚠️ Extension | ✅ Native |
| WebSocket support | ✅ Built-in | ⚠️ Channels | ⚠️ Extension | ✅ Built-in |
| Auto OpenAPI docs | ✅ Built-in | ❌ Manual | ❌ Extension | ❌ Manual |
| Pydantic validation | ✅ Native | ❌ Separate | ❌ Separate | ❌ Separate |
| Dependency Injection | ✅ `Depends()` | ⚠️ Signals | ❌ Manual | ❌ Manual |
| Performance (req/s) | ✅ ~60k | ⚠️ ~20k | ⚠️ ~10k | ✅ ~55k |
| Type safety | ✅ Full | ⚠️ Partial | ❌ None | ⚠️ Partial |

## Consequences

**Positive:**
- `Depends()` system maps directly to our DI container in `dependencies.py`
- Pydantic models at API boundary keep domain entities framework-agnostic
- Auto-generated `/docs` and `/redoc` reduce documentation overhead
- ASGI enables true async for voice streaming without thread blocking

**Negative:**
- FastAPI is the outermost layer only — domain and core have zero FastAPI imports
- Starlette underlying framework adds minor dependency weight

## Compliance Rule

`fastapi` imports are **only permitted** in `app/api/` and `app/dependencies.py`.  
Domain, ports, core, and adapters must have zero FastAPI knowledge.
