# ADR-0010: Context Enrichment Layer

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team  

## Context

Before each LLM call, the system must assemble a rich context containing conversation history, resume signals, JD requirements, emotion state, evaluation scores, and interview control parameters. Without a dedicated assembly layer, this logic bleeds into the orchestrator, making it impossible to test or optimize independently.

## Decision

Implement a dedicated **Context Enrichment Layer** (`ContextEnricher`) that acts as a pre-LLM assembly step. Nothing calls LLMProvider without first going through the enricher.

## EnrichedContext Structure

```python
@dataclass
class EnrichedContext:
    # Session identity
    session_id: str
    user_name: str
    target_role: str

    # Document signals (from resume + JD parser)
    resume_highlights: ResumeHighlights
    jd_highlights: JDHighlights

    # Conversation state (from MemoryManager)
    context_window: str           # 4-layer assembled string (≤3700 tokens)
    turn_count: int
    covered_topics: List[str]
    previous_questions: List[str] # deduplication guard

    # Interview control
    interview_type: InterviewType
    current_stage: SessionPhase
    difficulty: DifficultyLevel
    persona: PersonaConfig

    # Evaluation signals (from EvaluationEngine Redis cache)
    last_evaluation: Optional[EvaluationRecord]
    session_eval_avg: Optional[float]
    strong_dimensions: List[str]  # avg > 7.0
    weak_dimensions: List[str]    # avg < 4.0

    # Emotion signals (from EmotionEngine Redis cache)
    last_emotion: Optional[EmotionSnapshot]
    emotion_trend: Optional[str]  # STABLE | IMPROVING | WORSENING

    # Inferred candidate profile
    inferred_seniority: str       # JUNIOR | MID | SENIOR (from resume years)

    # Assembly metadata
    assembled_at: datetime
    total_tokens: int             # estimated for token budget compliance
```

## Assembly Algorithm

```
ContextEnricher.build(session_id):

  1. Parallel fetch via asyncio.gather():
     a. MemoryManager.get_primer(session_id)         → Redis O(1)
     b. MemoryManager.get_recent_turns(session_id)   → Redis LRANGE
     c. EvaluationEngine.get_latest(session_id)      → Redis HGETALL
     d. EvaluationEngine.get_session_aggregate()     → Redis LRANGE
     e. EmotionEngine.get_latest(session_id)         → Redis HGETALL
     f. EmotionEngine.get_session_trend(session_id)  → computed
     g. OrchestratorStateStore.load(session_id)      → Redis HGETALL

  2. ContextWindowAssembler.build() using fetched data

  3. Compute derived fields:
     - strong_dimensions / weak_dimensions from eval aggregate
     - emotion_trend from last 3 snapshots
     - inferred_seniority from resume years_experience

  4. Token count estimate via TokenCounter

  5. Return EnrichedContext

Latency target: ≤50ms (all reads from Redis cache, parallelized)
```

## 4-Layer Context Window

The assembled `context_window` string inside EnrichedContext follows a strict token budget:

```
Layer 1: Session Primer        ~800 tokens   NEVER trimmed
Layer 2: Compressed Summary    ~400 tokens   Trimmed first
Layer 3: Recent Turns (6)      ~1500 tokens  Trimmed second
Layer 4: Score Signals         ~200 tokens   Trimmed third
Current Instruction            ~300 tokens   NEVER trimmed
────────────────────────────────────────────
Total budget:                  3700 tokens   (leaves 1300 for LLM response)
```

## Fast Path Integration

The Fast Path Router intercepts before Context Enricher for maximum latency reduction:

```
Transcript arrives
    │
    ▼
FastPathRouter.check(transcript)
    │ matched (repeat/pause/volume)
    │ → handle immediately, no LLM, no enrichment
    │
    │ no match
    ▼
ContextEnricher.build(session_id)    ← enrichment only for real turns
    │
    ▼
PromptBuilder.build(enriched_ctx)
    │
    ▼
LLMProvider.stream_generate(prompt)
```

Fast path commands bypass the entire enrichment + LLM pipeline, saving 2–3 seconds for simple interactions.

## Consequences

- **Positive**: Orchestrator is clean — one call to enricher, one result, one prompt
- **Positive**: Enricher independently testable with mocked Redis reads
- **Positive**: Token budget enforced in one place — no scattered token counting
- **Positive**: Parallel fetches make assembly ≤50ms despite 7 Redis reads
- **Positive**: Adding a new signal (e.g., user confidence score) requires only enricher changes
- **Negative**: All signal providers must populate Redis before enricher reads — ordering dependency
- **Negative**: Redis as the data backbone means enricher degrades gracefully when signals are missing (not yet computed)
