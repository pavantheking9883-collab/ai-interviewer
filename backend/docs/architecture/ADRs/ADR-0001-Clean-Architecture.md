# ADR-0001: Clean Architecture Pattern

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** System Architecture Team  
**Technical Story:** Foundation architecture for AI Interview Platform

## Context

We are building an AI Interview Platform that will evolve rapidly with:
- Multiple LLM providers (Gemini, OpenAI, local models)
- Multiple STT/TTS providers
- Complex domain logic that must remain stable
- Need for comprehensive testing at all levels
- Requirement for horizontal scalability
- Long-term maintainability over 5+ years

The system requires an architecture that:
1. Isolates business logic from infrastructure concerns
2. Allows easy swapping of external services
3. Supports comprehensive automated testing
4. Enables multiple teams to work in parallel
5. Maintains clear boundaries and responsibilities

## Decision

We will implement **Clean Architecture** (also known as Hexagonal Architecture or Ports & Adapters) with the following layer structure:

```
domain/           → Pure business entities (zero external dependencies)
ports/            → Abstract interfaces for all I/O
adapters/         → Concrete implementations of ports
core/             → Business logic orchestration
infrastructure/   → Database, external services
api/              → HTTP/WebSocket entry points
shared/           → Cross-cutting utilities
```

### Dependency Rules

**Strict unidirectional dependencies pointing inward:**

1. **Domain** → depends on nothing
2. **Ports** → depends on domain only
3. **Core** → depends on domain + ports
4. **Adapters** → depends on domain + ports (implements ports)
5. **Infrastructure** → depends on domain + ports + core
6. **API** → depends on all layers (entry point)
7. **Shared** → depends on domain only

**Forbidden:**
- Infrastructure CANNOT import from Core
- Core CANNOT import concrete Adapters
- Domain CANNOT import anything outside standard library
- No circular dependencies between any layers

### Key Principles

1. **Dependency Inversion**: High-level modules never depend on low-level modules
2. **Interface Segregation**: Ports define minimal, focused contracts
3. **Testability**: Each layer testable in isolation with mocks
4. **Provider Independence**: External services abstracted behind ports
5. **Framework Independence**: Domain logic unaware of FastAPI, SQLAlchemy, etc.

## Alternatives Considered

### 1. Layered Architecture (N-Tier)
**Rejected because:**
- Tight coupling between layers
- Difficult to swap implementations
- Business logic bleeds into infrastructure
- Hard to test in isolation

### 2. Monolithic MVC
**Rejected because:**
- Unclear boundaries as system grows
- Models mix domain and persistence concerns
- Controllers become bloated
- Difficult to refactor

### 3. Microservices from Day 1
**Rejected because:**
- Premature complexity
- Network overhead for voice pipeline
- Operational burden too high for MVP
- Can evolve to microservices later if needed (Clean Architecture enables this)

### 4. Domain-Driven Design (DDD) Only
**Partially adopted:**
- We use DDD concepts (entities, value objects, aggregates)
- But Clean Architecture provides clearer structural guidance
- DDD tactical patterns applied within our domain layer

## Consequences

### Positive

1. **Provider Independence**: Switch LLM/STT/TTS with zero business logic changes
   - `LLM_PROVIDER=gemini` → `LLM_PROVIDER=ollama` via config only
   
2. **Testability**: Each layer tested independently
   - Domain: Pure unit tests, no mocks needed
   - Core: Business logic tested with mocked ports
   - Adapters: Integration tests with real services
   
3. **Parallel Development**: Teams can work on different layers simultaneously
   - Team A: Domain + Core (business logic)
   - Team B: Adapters (provider integrations)
   - Team C: API + Infrastructure (endpoints, database)
   
4. **Future-Proof**: Architecture decisions reversible
   - Postgres → MySQL: Change repository implementation
   - FastAPI → Flask: Reimplement API layer only
   - Monolith → Microservices: Core logic unchanged
   
5. **Onboarding**: New developers understand system quickly
   - Clear layer boundaries
   - Explicit dependencies
   - Predictable file organization

### Negative

1. **Initial Complexity**: More files and abstractions
   - **Mitigation**: Generator scripts, clear documentation
   - Trade-off worth it for long-term maintainability

2. **Boilerplate**: Port interfaces + adapters + factories
   - **Mitigation**: Factories centralize instantiation
   - Boilerplate is predictable and easy to generate

3. **Learning Curve**: Team must understand Clean Architecture
   - **Mitigation**: This ADR, architecture review sessions
   - Validation script enforces rules automatically

4. **Performance**: Extra indirection through interfaces
   - **Impact**: Negligible (microseconds per call)
   - Python function calls are already relatively expensive
   - Benefits far outweigh minor performance cost

## Compliance

### Validation

Architecture compliance enforced via:

```bash
# Automated validation (CI pipeline)
python scripts/validate_architecture.py
```

This script checks:
- Domain has zero external dependencies
- Layer dependencies respect boundaries
- No circular dependencies
- Import violations automatically detected

### Enforcement Mechanisms

1. **Pre-commit hooks**: Run architecture validation before every commit
2. **CI pipeline**: Fail builds on architecture violations
3. **Code review**: Reviewers check layer boundaries
4. **Documentation**: This ADR + inline comments reference layer rules

## Examples

### ✅ Correct: Core uses Port interface

```python
# core/interview/orchestrator.py
from app.ports.llm_provider import LLMProvider  # Port interface

class InterviewOrchestrator:
    def __init__(self, llm: LLMProvider):  # Depend on abstraction
        self.llm = llm
    
    async def generate_question(self):
        response = await self.llm.generate(prompt)  # Call through interface
```

### ❌ Incorrect: Core imports concrete Adapter

```python
# core/interview/orchestrator.py
from app.adapters.llm.gemini_adapter import GeminiAdapter  # ❌ Concrete class

class InterviewOrchestrator:
    def __init__(self):
        self.llm = GeminiAdapter()  # ❌ Tight coupling
```

### ✅ Correct: Adapter implements Port

```python
# adapters/llm/gemini_adapter.py
from app.ports.llm_provider import LLMProvider  # Port interface

class GeminiAdapter(LLMProvider):  # Implements interface
    async def generate(self, prompt: str) -> str:
        # Implementation details
```

## Related ADRs

- ADR-0002: FastAPI Framework
- ADR-0007: LLM Provider Abstraction
- ADR-0009: Redis Session Architecture
- ADR-0010: Event Bus Architecture

## References

- [Clean Architecture (Robert C. Martin)](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
- [Hexagonal Architecture (Alistair Cockburn)](https://alistair.cockburn.us/hexagonal-architecture/)
- [Ports and Adapters Pattern](https://herbertograca.com/2017/09/14/ports-adapters-architecture/)
- Internal: `backend/docs/architecture/CLEAN_ARCHITECTURE.md`

## Revision History

| Date | Author | Change |
|------|--------|--------|
| 2026-07-05 | Architecture Team | Initial decision |
