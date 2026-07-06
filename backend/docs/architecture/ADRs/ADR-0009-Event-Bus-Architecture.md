# ADR-0009: Event Bus Architecture

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team  

## Context

The AI interview system has multiple engines that must react to session events without direct coupling:

- **Scoring Engine**: React to `AnswerReceived` → score answer
- **Evaluation Engine**: React to `AnswerReceived` → multi-dim evaluation  
- **Emotion Engine**: React to `AnswerReceived` → analyze behavioral signals
- **Analytics Engine**: React to `TurnCompleted` → update running metrics
- **Feedback Engine**: React to `InterviewCompleted` → generate report
- **WebSocket Handler**: React to `ReportReady` → notify client

If each engine directly calls the next, we get a chain of tight couplings that is fragile, untestable, and hard to extend. Adding a new reaction (e.g., a notification service) requires modifying the orchestrator.

## Decision

Implement a **Domain Event Bus** with publish/subscribe semantics. All post-turn side effects are decoupled via events.

## Domain Events

```python
# app/shared/events.py

SessionStarted(DomainEvent):     session_id, interview_type, persona_id
QuestionGenerated(DomainEvent):  session_id, question_id, question_type, turn_no
AnswerReceived(DomainEvent):     session_id, answer_id, transcript, turn_no
AnswerScored(DomainEvent):       session_id, turn_no, score
EvaluationUpdated(DomainEvent):  session_id, turn_no, evaluation_record
EmotionDetected(DomainEvent):    session_id, turn_no, dominant_signal
TurnCompleted(DomainEvent):      session_id, turn_no, duration_ms
InterviewCompleted(DomainEvent): session_id, total_turns, overall_score
FeedbackGenerated(DomainEvent):  session_id, report_id
ReportReady(DomainEvent):        session_id, report_id, pdf_url
FastPathDetected(DomainEvent):   session_id, command, turn_no
```

## EventBus Port Interface

```python
# app/ports/event_bus.py

class EventBus(Protocol):
    async def publish(self, channel: str, event: DomainEvent) -> None: ...
    async def subscribe(self, channel: str, handler: Callable[[DomainEvent], Awaitable[None]]) -> str: ...
    async def unsubscribe(self, subscription_id: str) -> None: ...
```

## Adapter Implementations

### InMemoryEventBusAdapter (Phase 0+1, Development/Testing)
- `asyncio` queue-based publish/subscribe
- Zero external dependencies
- Perfect for unit testing — no Redis needed
- Guaranteed delivery within process

### RedisEventBusAdapter (Phase 3+, Production)
- Redis Pub/Sub channels: `event_bus:{event_type}`
- JSON-serialized DomainEvent payloads
- Fan-out to multiple subscriber processes (STT worker, report worker)
- Non-persistent (fire-and-forget) — acceptable for voice pipeline events

## Event Flow: Turn Completion

```
InterviewOrchestrator._execute_turn()
    │
    ├── EvaluationEngine.evaluate_async()   asyncio.create_task (fire-and-forget)
    ├── EmotionEngine.analyze_async()       asyncio.create_task (fire-and-forget)
    ├── AnalyticsEngine.record_turn()       asyncio.create_task (fire-and-forget)
    │
    └── EventBus.publish("turns", TurnCompleted(...))
                │
                ▼ Redis Pub/Sub channel: event_bus:turn_completed
                │
                ├── WebSocketHandler (subscribed) → sends turn_end event to client
                └── AnalyticsEngine (subscribed)  → updates session counters
```

## Event Delivery Guarantees

| Scenario | Guarantee |
|---|---|
| Same-process events | ✅ Ordered, reliable delivery |
| Cross-process via Redis Pub/Sub | ⚠️ At-most-once (no persistence) |
| Critical events (report generation) | Use task queue (Celery/Redis Streams) not Pub/Sub |
| Side-effect events (scoring, emotion) | At-most-once acceptable — non-blocking |

**For events that must not be lost** (ReportReady, FeedbackGenerated): use Redis Streams with consumer groups, not Pub/Sub.

## Channel Naming Convention

```
event_bus:{event_type}    # Domain events
session:{id}:events       # Session-scoped events
transcript:{session_id}   # STT transcript delivery
audio:{session_id}        # Audio frame pipeline
```

## Testing Strategy

```python
# Unit tests use InMemoryEventBusAdapter
@pytest.fixture
def event_bus() -> EventBus:
    return InMemoryEventBusAdapter()

# Verify event was published
async def test_turn_publishes_event(event_bus):
    received = []
    await event_bus.subscribe("turns", lambda e: received.append(e))
    # ... run orchestrator turn ...
    assert any(isinstance(e, TurnCompleted) for e in received)
```

## Alternatives Considered

- **Direct method calls**: Rejected — tight coupling, untestable, hard to extend
- **Celery task queue**: Overkill for in-process events; use for long-running background jobs (report generation)
- **Apache Kafka**: Operational overhead too high for MVP; Redis Streams gives 80% of benefits
- **RabbitMQ**: Good but Redis already in stack — prefer single technology for simplicity

## Consequences

- **Positive**: Orchestrator has no direct knowledge of Scoring/Emotion/Analytics engines
- **Positive**: New reactions (e.g., notifications, audit logs) added without modifying orchestrator
- **Positive**: Each subscriber independently testable
- **Positive**: Event history in Redis Streams enables replay for debugging
- **Negative**: Event-driven code harder to trace than direct calls — mitigated by correlation IDs in all events
- **Negative**: At-most-once delivery means rare score/evaluation drops — acceptable (async background effect)
