"""
Phase 0 & 1 scaffold script.
Run once: python scaffold.py
Creates all directories and __init__.py stubs.
"""
import os
from pathlib import Path

BASE = Path(__file__).parent

DIRS = [
    "app",
    "app/api", "app/api/v1", "app/api/v1/routers", "app/api/ws",
    "app/core",
    "app/core/interview", "app/core/interview/decision",
    "app/core/interview/prompts",
    "app/core/interview/prompts/system",
    "app/core/interview/prompts/questions",
    "app/core/interview/prompts/scoring",
    "app/core/interview/prompts/evaluation",
    "app/core/interview/prompts/feedback",
    "app/core/emotion",
    "app/core/context",
    "app/core/conversation",
    "app/core/resume",
    "app/core/jd",
    "app/core/auth",
    "app/core/audio",
    "app/core/stt",
    "app/core/llm",
    "app/domain", "app/domain/entities", "app/domain/value_objects",
    "app/ports",
    "app/adapters",
    "app/adapters/llm", "app/adapters/stt", "app/adapters/vad",
    "app/adapters/tts", "app/adapters/storage",
    "app/adapters/cache", "app/adapters/events",
    "app/infrastructure",
    "app/infrastructure/database", "app/infrastructure/database/models",
    "app/infrastructure/repositories", "app/infrastructure/redis",
    "app/shared",
    "app/shared/logging", "app/shared/utils",
    "app/shared/middleware", "app/shared/telemetry",
    "alembic", "alembic/versions",
    "tests", "tests/unit", "tests/integration", "tests/e2e",
    "config", "config/personas",
    "scripts", "scripts/load_test", "scripts/runbooks",
    "templates",
]

INIT_DIRS = [
    "app", "app/api", "app/api/v1", "app/api/v1/routers", "app/api/ws",
    "app/core",
    "app/core/interview", "app/core/interview/decision",
    "app/core/emotion", "app/core/context", "app/core/conversation",
    "app/core/resume", "app/core/jd", "app/core/auth",
    "app/core/audio", "app/core/stt", "app/core/llm",
    "app/domain", "app/domain/entities", "app/domain/value_objects",
    "app/ports",
    "app/adapters",
    "app/adapters/llm", "app/adapters/stt", "app/adapters/vad",
    "app/adapters/tts", "app/adapters/storage",
    "app/adapters/cache", "app/adapters/events",
    "app/infrastructure",
    "app/infrastructure/database", "app/infrastructure/database/models",
    "app/infrastructure/repositories", "app/infrastructure/redis",
    "app/shared",
    "app/shared/logging", "app/shared/utils",
    "app/shared/middleware", "app/shared/telemetry",
    "tests", "tests/unit", "tests/integration", "tests/e2e",
]

for d in DIRS:
    (BASE / d).mkdir(parents=True, exist_ok=True)
    print(f"  DIR  {d}")

for d in INIT_DIRS:
    init = BASE / d / "__init__.py"
    if not init.exists():
        init.write_text('"""Package."""\n')
        print(f"  INIT {d}/__init__.py")

print("\nScaffold directories created.")
