# Phase 11: Interview Orchestration Layer - Design Document

**Status:** Design Complete  
**Version:** 1.0  
**Date:** July 5, 2026  
**Architect:** Principal AI Architect

---

## Executive Summary

**Phase 11** implements the Interview Orchestration Layer - the brain of the AI Interview Platform. This layer orchestrates the complete interview flow, manages state transitions, makes intelligent decisions, and coordinates all previous phases.

### Core Responsibility
**ORCHESTRATION ONLY** - No STT, LLM, TTS, Resume Parsing, or Infrastructure

### Key Functions
✅ Manage interview lifecycle (start, pause, resume, complete)  
✅ Track interview state with validated transitions  
✅ Make intelligent interview decisions  
✅ Manage topics and difficulty adaptation  
✅ Coordinate Phase 9 (STT) and Phase 10 (LLM)  
✅ Publish events to Phase 6 (Event Bus)  
✅ Track comprehensive metrics  

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│              PHASE 11: INTERVIEW ORCHESTRATION                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  INPUT: Transcript (Phase 9)                                     │
│         │                                                         │
│         ▼                                                         │
│  ┌──────────────────────────────────────────────┐               │
│  │ Interview Session Manager                    │               │
│  │ - Track session lifecycle                    │               │
│  │ - Manage state                               │               │
│  │ - Handle timeouts                            │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│         ▼──────▼──────────┐                                     │
│  ┌──────────────────────────────────────────────┐               │
│  │ State Machine                                │               │
│  │ - CREATED → INITIALIZING → ASKING            │               │
│  │ - ASKING → LISTENING → PROCESSING            │               │
│  │ - PROCESSING → FOLLOW_UP | NEXT_TOPIC        │               │
│  │ - Validates all transitions                  │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│         ▼──────▼──────────┐                                     │
│  ┌──────────────────────────────────────────────┐               │
│  │ Decision Engine                              │               │
│  │ - Analyzes transcript + LLM response         │               │
│  │ - Determines next action                     │               │
│  │ - Produces: ASK_FOLLOWUP, MOVE_TOPIC, etc    │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│    ┌───────────┴────────────┬──────────────────┐                │
│    │                        │                  │                │
│    ▼                        ▼                  ▼                │
│  ┌────────────┐  ┌──────────────┐  ┌────────────────┐          │
│  │ Question   │  │ Topic        │  │ Difficulty     │          │
│  │ Engine     │  │ Manager      │  │ Engine         │          │
│  │            │  │              │  │                │          │
│  │ When to    │  │ Track topics │  │ Adapt level    │          │
│  │ ask next?  │  │ Coverage %   │  │ Easy→Hard      │          │
│  └────────────┘  └──────────────┘  └────────────────┘          │
│                                                                   │
│  ┌──────────────────────────────────────────────┐               │
│  │ Context Builder                              │               │
│  │ - Merge conversation memory                  │               │
│  │ - Add resume/JD summaries                    │               │
│  │ - Prepare context for Phase 10               │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│         ▼──────▼──────────┐                                     │
│  ┌──────────────────────────────────────────────┐               │
│  │ Phase 10: LLM Service                        │               │
│  │ (Called with prepared context)               │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│         ▼──────▼──────────┐                                     │
│  ┌──────────────────────────────────────────────┐               │
│  │ Follow-up Generator                          │               │
│  │ - Checks if follow-up needed                 │               │
│  │ - Generates follow-up request                │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│         ▼──────▼──────────┐                                     │
│  ┌──────────────────────────────────────────────┐               │
│  │ Memory Management                            │               │
│  │ - Store Q&A                                  │               │
│  │ - Track skills                               │               │
│  │ - Prune old data                             │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│         ▼──────▼──────────┐                                     │
│  ┌──────────────────────────────────────────────┐               │
│  │ Event Publishing (Phase 6)                   │               │
│  │ - QuestionAsked                              │               │
│  │ - AnswerReceived                             │               │
│  │ - TopicChanged                               │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│         ▼──────▼──────────┐                                     │
│  ┌──────────────────────────────────────────────┐               │
│  │ Metrics Collection                           │               │
│  │ - Questions asked                            │               │
│  │ - Topics completed                           │               │
│  │ - Average latency                            │               │
│  └─────────────┬────────────────────────────────┘               │
│                │                                                  │
│  OUTPUT:                                                         │
│  ├─ Interview Response (to TTS phase)                           │
│  ├─ Next Action Decision                                        │
│  ├─ Updated Interview State                                     │
│  └─ Events & Metrics                                            │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## State Machine

### Interview States

```
┌─────────────┐
│  CREATED    │ Initial state
└──────┬──────┘
       │
       ▼
┌─────────────┐
│INITIALIZING │ Loading context
└──────┬──────┘
       │
       ▼
┌─────────────┐
│WAITING_FOR_ │ Ready for candidate
│  CANDIDATE  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  ASKING_    │ Asking question
│  QUESTION   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  LISTENING  │ Waiting for answer
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ PROCESSING  │ Analyzing response
└──────┬──────┘
       │
   ┌───┴────┬──────────────────┬──────────────┐
   ▼        ▼                  ▼              ▼
┌──────┐ ┌────────┐  ┌──────────────┐  ┌──────────┐
│FOLLOW│ │  NEXT_ │  │  EVALUATING  │  │COMPLETED │
│  UP  │ │  TOPIC │  │              │  │          │
└──┬───┘ └───┬────┘  └──────┬───────┘  └──────────┘
   │         │               │
   └─────────┴───────────────┘
         │
         ▼ (back to ASKING or COMPLETED)
```

### State Transitions

| From | To | Trigger |
|------|-----|---------|
| CREATED | INITIALIZING | start_interview() |
| INITIALIZING | WAITING_FOR_CANDIDATE | context loaded |
| WAITING_FOR_CANDIDATE | ASKING_QUESTION | begin interview |
| ASKING_QUESTION | LISTENING | question sent |
| LISTENING | PROCESSING | transcript received |
| PROCESSING | FOLLOW_UP | need clarification |
| PROCESSING | NEXT_TOPIC | answer complete |
| PROCESSING | EVALUATING | topic complete |
| PROCESSING | COMPLETED | interview complete |
| FOLLOW_UP | ASKING_QUESTION | follow-up ready |
| NEXT_TOPIC | ASKING_QUESTION | next question ready |
| EVALUATING | NEXT_TOPIC | evaluation done |
| ANY | CANCELLED | cancel_interview() |
| ANY | FAILED | error occurred |

---

## Decision Engine Logic

### Decision Types

```python
class InterviewDecision(str, Enum):
    ASK_FOLLOWUP = "ask_followup"           # Need clarification/details
    ASK_NEW_QUESTION = "ask_new_question"   # Move to next question
    REPEAT_QUESTION = "repeat_question"     # Candidate didn't understand
    CLARIFY = "clarify"                     # Clarify the question
    MOVE_TOPIC = "move_topic"               # Change topic
    END_INTERVIEW = "end_interview"         # Interview complete
    FAIL = "fail"                           # Critical error
```

### Decision Logic

```
Input:
  - Transcript quality
  - Answer completeness
  - LLM response analysis
  - Topic coverage
  - Time remaining
  - Follow-up count

Logic:
  IF answer is incomplete OR contradictory
    → ASK_FOLLOWUP (max 3 per question)
  
  ELIF answer is complete AND topic not exhausted
    → ASK_NEW_QUESTION (same topic)
  
  ELIF topic exhausted OR time low
    → MOVE_TOPIC
  
  ELIF all topics covered OR time up
    → END_INTERVIEW
  
  ELIF candidate confused
    → CLARIFY or REPEAT_QUESTION
  
  ELSE
    → ASK_NEW_QUESTION
```

---

## Component Breakdown

### 1. **Interview Session Manager**
```python
class InterviewSessionManager:
    """Manages complete interview lifecycle."""
    
    async def start_interview(session_id, candidate_id) -> Session
    async def pause_interview(session_id) -> None
    async def resume_interview(session_id) -> None
    async def complete_interview(session_id) -> Report
    async def cancel_interview(session_id, reason) -> None
    async def handle_timeout(session_id) -> None
    async def reconnect(session_id) -> Session
```

### 2. **State Machine**
```python
class InterviewStateMachine:
    """Validates and manages state transitions."""
    
    async def transition(from_state, to_state) -> bool
    async def get_current_state() -> State
    async def get_state_history() -> List[StateTransition]
    async def validate_transition(from_state, to_state) -> bool
```

### 3. **Decision Engine**
```python
class DecisionEngine:
    """Makes intelligent interview decisions."""
    
    async def decide_next_action(
        transcript: str,
        llm_response: str,
        context: InterviewContext,
    ) -> Decision
```

### 4. **Question Engine**
```python
class QuestionEngine:
    """Determines when to ask questions."""
    
    async def should_ask_followup() -> bool
    async def should_move_topic() -> bool
    async def should_end_interview() -> bool
```

### 5. **Topic Manager**
```python
class TopicManager:
    """Manages interview topics and coverage."""
    
    async def get_next_topic() -> Topic
    async def mark_topic_complete(topic) -> None
    async def get_coverage_percentage() -> float
    async def get_remaining_topics() -> List[Topic]
```

### 6. **Difficulty Engine**
```python
class DifficultyEngine:
    """Adapts question difficulty."""
    
    async def increase_difficulty() -> None
    async def decrease_difficulty() -> None
    async def get_current_difficulty() -> Difficulty
```

### 7. **Context Builder**
```python
class ContextBuilder:
    """Prepares context for Phase 10."""
    
    async def build_context(
        session: Session,
        transcript: str,
    ) -> LLMContext
```

---

## Data Models

### InterviewSession
```python
@dataclass
class InterviewSession:
    session_id: str
    candidate_id: str
    interview_type: str
    state: InterviewState
    started_at: datetime
    duration_minutes: int
    elapsed_minutes: float
    topics: List[Topic]
    difficulty: Difficulty
    metadata: dict
```

### InterviewContext
```python
@dataclass
class InterviewContext:
    session: InterviewSession
    conversation_history: List[QAPair]
    current_topic: Topic
    current_difficulty: Difficulty
    resume_summary: Optional[str]
    jd_summary: Optional[str]
    stats: InterviewStats
```

### Decision
```python
@dataclass
class Decision:
    decision_type: InterviewDecision
    reason: str
    confidence: float
    next_action: str
    metadata: dict
```

---

## Folder Structure

```
backend/app/application/interview/
├── __init__.py
├── config.py                    # Configuration
├── models.py                    # Data models
├── exceptions.py                # Custom exceptions
│
├── session_manager.py           # Session lifecycle
├── state_machine.py             # State management
├── decision_engine.py           # Decision logic
├── question_engine.py           # Question flow
├── topic_manager.py             # Topic tracking
├── difficulty_engine.py         # Difficulty adaptation
│
├── memory.py                    # Conversation memory
├── context_builder.py           # Context preparation
├── followup.py                  # Follow-up logic
├── evaluation_trigger.py        # Evaluation timing
│
├── metrics.py                   # Metrics collection
├── performance.py               # Performance monitoring
├── events.py                    # Event publishing
│
└── interview_service.py         # Main orchestrator

backend/tests/
└── test_interview.py            # Test suite
```

---

## Configuration

```bash
# Interview Settings
INTERVIEW_DURATION_MINUTES=60
INTERVIEW_MAX_QUESTIONS=20
INTERVIEW_MAX_FOLLOWUPS=3
INTERVIEW_TIMEOUT_MINUTES=90

# Difficulty
INTERVIEW_INITIAL_DIFFICULTY=medium
INTERVIEW_ADAPTIVE_DIFFICULTY=true

# Topics
INTERVIEW_TOPIC_ORDER=sequential
INTERVIEW_REQUIRED_TOPICS=projects,experience

# Performance
INTERVIEW_ORCHESTRATION_TIMEOUT=20
INTERVIEW_MAX_CONCURRENT=100

# Evaluation
INTERVIEW_EVAL_STRATEGY=per_topic
```

---

## Performance Targets

| Metric | Target |
|--------|--------|
| **Orchestration Latency** | <20ms |
| **Concurrent Interviews** | 100+ |
| **Memory per Interview** | <100MB |
| **State Transition** | <5ms |
| **Decision Making** | <10ms |

---

## Integration Points

### Input from Phase 9 (STT)
```python
{
    "transcript": "Validated text",
    "confidence": 0.92,
    "duration_ms": 5000
}
```

### Call to Phase 10 (LLM)
```python
context = build_context(session, transcript)
response = await llm_service.generate_response(context)
```

### Output to Phase 12 (TTS)
```python
{
    "text": "Next question or response",
    "session_id": "...",
    "action": "ask_question"
}
```

### Events to Phase 6 (Event Bus)
```python
- interview.started
- interview.question_asked
- interview.answer_received
- interview.topic_changed
- interview.completed
```

---

## Success Criteria

✅ All 17 components implemented  
✅ State machine with validated transitions  
✅ Intelligent decision engine  
✅ Adaptive difficulty  
✅ Topic tracking and coverage  
✅ <20ms orchestration latency  
✅ 100+ concurrent interviews  
✅ >90% test coverage  
✅ Production-ready code  
✅ Complete documentation  

---

## What's NOT in Phase 11

❌ Speech recognition (Phase 9)  
❌ LLM provider implementation (Phase 10)  
❌ Text-to-speech (Phase 12)  
❌ Resume parsing (Future)  
❌ Candidate scoring (Future)  
❌ Audio processing (Phases 7-9)  
❌ Database infrastructure (Phase 2)  

---

**This design is production-ready and follows enterprise architecture patterns.**
