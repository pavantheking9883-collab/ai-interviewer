# Feature Flag Framework

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Implementation:** Phase 2+

---

## Overview

Feature flags allow deploying code with incomplete features without risk. A flag controls whether code paths execute at runtime — no redeployment required to toggle behaviour.

### Use Cases

1. **Phased rollout** — Deploy Phase 9 LLM integration but keep it OFF until validation is complete
2. **A/B testing** — Test Gemini 2.0 vs. Qwen 2.5 with 10% traffic split
3. **Kill switch** — Disable emotion detection immediately if it regresses latency
4. **Environment-specific** — Enable analytics in staging but not production
5. **User-specific** — Beta users get access to group discussion mode

---

## Flag Naming Convention

```
FEATURE_<CATEGORY>_<NAME>
```

### Categories

| Category | Examples |
|----------|---------| 
| `FEATURE_AUTH_*` | OAuth providers, MFA |
| `FEATURE_VOICE_*` | VAD, STT, TTS engines |
| `FEATURE_LLM_*` | Providers, fallback modes, streaming |
| `FEATURE_INTERVIEW_*` | Types (panel, group discussion, system design) |
| `FEATURE_ENGINE_*` | Scoring, evaluation, emotion detection |
| `FEATURE_ANALYTICS_*` | Dashboards, exports |
| `FEATURE_ADMIN_*` | Admin console features |

---

## Flag Registry

All flags are defined in `app/config.py` (Settings class) and documented here.

### Authentication Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_AUTH_JWT` | `true` | 2 | JWT authentication |
| `FEATURE_AUTH_OAUTH_GOOGLE` | `false` | 2 | Google OAuth (disabled until keys provisioned) |
| `FEATURE_AUTH_OAUTH_GITHUB` | `false` | 2 | GitHub OAuth |
| `FEATURE_AUTH_MFA` | `false` | Future | Multi-factor authentication |

### Voice Pipeline Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_VOICE_VAD_WEBRTC` | `true` | 6 | WebRTC VAD (primary) |
| `FEATURE_VOICE_VAD_SILERO` | `false` | Future | Silero VAD ONNX (alternative) |
| `FEATURE_VOICE_STT_WHISPER` | `true` | 7 | Faster-Whisper STT |
| `FEATURE_VOICE_STT_DEEPGRAM` | `false` | Future | Deepgram API fallback |

### LLM Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_LLM_GEMINI` | `true` | 9 | Google Gemini (primary provider) |
| `FEATURE_LLM_OPENAI` | `false` | Future | OpenAI GPT-4o (premium tier) |
| `FEATURE_LLM_OLLAMA` | `false` | Future | Local Qwen/Llama (self-hosted) |
| `FEATURE_LLM_FALLBACK_LIBRARY` | `true` | 9 | Question library fallback when LLM circuit opens |
| `FEATURE_LLM_STREAMING` | `true` | 9 | Token streaming (vs. batched response) |

### Interview Type Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_INTERVIEW_TECHNICAL` | `true` | MVP | Technical interviews |
| `FEATURE_INTERVIEW_BEHAVIORAL` | `true` | MVP | Behavioural interviews |
| `FEATURE_INTERVIEW_PANEL` | `false` | Future | Panel interviews (multi-agent) |
| `FEATURE_INTERVIEW_GROUP_DISCUSSION` | `false` | Future | Group discussion mode |
| `FEATURE_INTERVIEW_SYSTEM_DESIGN` | `false` | Future | System design interviews |

### Intelligence Engine Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_ENGINE_DECISION` | `true` | 12 | Decision engine (adaptive question selection) |
| `FEATURE_ENGINE_EVALUATION` | `true` | 13 | Multi-dimensional answer evaluation |
| `FEATURE_ENGINE_EMOTION` | `false` | 15 | Emotion detection (experimental) |
| `FEATURE_ENGINE_SCORING` | `true` | 14 | Answer scoring |
| `FEATURE_ENGINE_CONTEXT_ENRICHER` | `true` | 10 | Context enrichment layer |

### TTS Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_TTS_EDGE` | `true` | 17 | Microsoft Edge TTS (default) |
| `FEATURE_TTS_ELEVENLABS` | `false` | Future | ElevenLabs (premium voices) |
| `FEATURE_TTS_AZURE` | `false` | Future | Azure TTS (paid tier) |
| `FEATURE_TTS_PIPER` | `false` | Future | Piper TTS (fully offline) |
| `FEATURE_TTS_SENTENCE_BUFFERING` | `true` | 17 | Stream TTS per sentence (vs. full response) |

### Analytics & Reporting Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_ANALYTICS_SESSION_INSIGHTS` | `true` | 19 | Per-session analytics |
| `FEATURE_ANALYTICS_USER_TRENDS` | `true` | 19 | Historical trend analysis |
| `FEATURE_ANALYTICS_EXPORT_PDF` | `true` | 19 | PDF report generation |
| `FEATURE_ANALYTICS_EXPORT_CSV` | `false` | Future | CSV data export |
| `FEATURE_ANALYTICS_ADMIN_DASHBOARD` | `false` | Future | Admin analytics panel |

### Admin Flags

| Flag | Default | Phase | Description |
|------|---------|-------|-------------|
| `FEATURE_ADMIN_USER_MANAGEMENT` | `false` | 19 | Admin user CRUD |
| `FEATURE_ADMIN_SESSION_REPLAY` | `false` | Future | Session audio replay (requires privacy review) |
| `FEATURE_ADMIN_QUESTION_BANK` | `false` | Future | Custom question upload |

---

## Implementation

### Phase 0+1: Config-based flags (current)

Flags live in `app/config.py` as Pydantic `Settings` fields:

```python
# app/config.py
class Settings(BaseSettings):
    FEATURE_AUTH_JWT: bool = Field(default=True)
    FEATURE_LLM_GEMINI: bool = Field(default=True)
    FEATURE_INTERVIEW_PANEL: bool = Field(default=False)
    FEATURE_ENGINE_EMOTION: bool = Field(default=False)
    # ... all flags enumerated
```

Consuming a flag:

```python
from app.config import get_settings

settings = get_settings()

if settings.FEATURE_ENGINE_EMOTION:
    emotion_snapshot = await emotion_engine.analyze(transcript)
else:
    emotion_snapshot = None  # feature disabled — graceful degradation
```

### Phase 20+: Redis-backed dynamic flags (runtime toggle)

For runtime changes without redeployment:

```python
# app/shared/feature_flags.py

class FeatureFlagManager:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def is_enabled(self, flag_name: str, user_id: str | None = None) -> bool:
        # 1. User-specific override
        if user_id:
            user_override = await self.redis.get(f"flag:{flag_name}:user:{user_id}")
            if user_override is not None:
                return user_override == b"1"

        # 2. Global flag state in Redis
        global_state = await self.redis.get(f"flag:{flag_name}")
        if global_state is not None:
            return global_state == b"1"

        # 3. Fall back to config.py default
        return getattr(get_settings(), flag_name, False)
```

Admin API to toggle at runtime:

```python
@admin_router.post("/flags/{flag_name}/enable")
async def enable_flag(flag_name: str, percentage: int = 100):
    if percentage == 100:
        await redis.set(f"flag:{flag_name}", "1")
    else:
        # Gradual rollout: enable for X% of users
        await redis.set(f"flag:{flag_name}:rollout_pct", str(percentage))
```

---

## Testing with Flags

### Override in unit tests

```python
@pytest.fixture
def enable_emotion_engine(monkeypatch):
    monkeypatch.setenv("FEATURE_ENGINE_EMOTION", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()

async def test_turn_with_emotion_enabled(enable_emotion_engine):
    result = await orchestrator.execute_turn(...)
    assert result.emotion is not None
```

### Validate graceful degradation

```python
async def test_turn_emotion_disabled():
    # Default: FEATURE_ENGINE_EMOTION = False
    result = await orchestrator.execute_turn(...)
    assert result.emotion is None  # graceful no-op when flag OFF
```

---

## Environment-Specific Configuration

```bash
# .env.dev — enable experimental features for testing
FEATURE_ENGINE_EMOTION=true
FEATURE_INTERVIEW_PANEL=true

# .env.staging — validate before production
FEATURE_ENGINE_EMOTION=true
FEATURE_INTERVIEW_PANEL=false

# .env.prod — conservative, only validated features
FEATURE_ENGINE_EMOTION=false
FEATURE_INTERVIEW_PANEL=false
```

---

## Phased Rollout Example

```
Week 1:  Deploy code with FEATURE_INTERVIEW_PANEL=false (dark launch)
Week 2:  Enable for 10% of users via Redis rollout_pct
Week 3:  Validate metrics (latency, errors, user satisfaction)
Week 4:  If healthy → increase to 50%
Week 5:  Full rollout → FEATURE_INTERVIEW_PANEL=true in production config
Week 8+: Remove flag and clean up conditional code
```

---

## Best Practices

1. **Default to OFF** — New features default to `false` until validated
2. **Document in registry** — Every new flag goes in this file
3. **Major flags warrant an ADR** — e.g., "ADR-0013: Panel Interview Mode"
4. **Remove stale flags** — After 3 months at 100% rollout, delete flag and clean up code
5. **Monitor flag impact** — Track latency/error rate per flag state in Grafana
6. **Kill switch mindset** — Critical path flags must be toggleable in <60 seconds
7. **Test both paths** — Write tests for flag ON and flag OFF behaviour

---

*Feature flags are temporary scaffolding. Clean them up after rollout is complete.*
