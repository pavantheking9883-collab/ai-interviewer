# ADR-0008: Redis Session Architecture

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team, DevOps  

## Context

The AI interview platform has two scaling challenges:

1. **Stateful WebSocket sessions**: Each active interview session carries ~200KB of state (conversation turns, orchestrator state, topic plan, scores). This state must survive server restarts, worker reassignments, and reconnections.

2. **Concurrent audio streams**: Up to 500 concurrent sessions each publishing audio frames and consuming transcripts with sub-100ms latency.

A pure in-process solution cannot scale horizontally. The session store must be external, fast, and durable enough for 4-hour sessions.

## Decision

Use **Redis 7** as the primary session state store with the following key architecture:

### Redis as the Source of Truth for Session State

All session state lives in Redis. API workers are completely stateless. Any worker can handle any request.

### Key Schema

```
session:{id}:state          Hash    4h TTL    OrchestratorState fields
session:{id}:memory         List    4h TTL    Serialized ConversationTurn JSON
session:{id}:primer         String  4h TTL    Serialized SessionPrimer
session:{id}:summary        String  4h TTL    Compressed turn summary
session:{id}:context        String  30m TTL   Assembled context window
session:{id}:topic_plan     String  4h TTL    Topic plan JSON
session:{id}:emotion        Hash    4h TTL    Latest EmotionSnapshot signals
session:{id}:evaluation     List    4h TTL    Last 6 EvaluationRecord JSON
session:{id}:analytics      Hash    4h TTL    Running analytics counters
session:{id}:fast_path      String  4h TTL    Last fast-path command

user:{id}:rate_limit        String  60s TTL   Request count (sliding window)
token:blacklist:{jti}       String  token TTL "revoked" marker

audio:{session_id}          Stream  10m TTL   Redis Stream for audio frames
transcript:{session_id}     Pub/Sub N/A        Transcript events channel
event_bus:{channel}         Pub/Sub N/A        Domain event payloads
```

### Redis Data Structures Used

| Key Pattern | Redis Type | Why |
|---|---|---|
| Session state | Hash | O(1) field access; partial updates |
| Conversation memory | List | RPUSH/LRANGE for ordered turns |
| Audio pipeline | Stream | XADD/XREAD with consumer groups for STT workers |
| Transcript events | Pub/Sub | Fan-out to WS worker holding connection |
| Event bus | Pub/Sub | Domain event broadcasting |
| Rate limiting | String + INCR | Atomic increment with TTL |
| Token blacklist | String | Key existence = revoked; auto-expiry |

## WebSocket Scaling Strategy

### Phase 1 (MVP, ≤500 sessions): Sticky Sessions

Load balancer routes all requests for a `session_id` to the same WS worker. Redis is authoritative state; in-memory cache is a read-through layer.

```
Client → LB → [session affinity by session_id] → WS Worker A
                                                    ↓ reads/writes
                                                  Redis
```

### Phase 2 (Scale, >500 sessions): Redis Pub/Sub Fan-Out

Any WS worker can hold any connection. Events published to Redis channels are consumed by the worker holding the connection.

```
REST Worker  →  Pub/Sub: event_bus:{channel}  →  WS Worker A (subscribed)
STT Worker   →  Pub/Sub: transcript:{id}      →  WS Worker B (subscribed)
```

**Architecture supports both modes from day one** — Phase 2 is a deployment config change, not a code refactor.

## Memory Sizing

```
Per session memory footprint:
  OrchestratorState:    ~2KB
  ConversationMemory:   ~50KB (6 turns × ~8KB per turn)
  SessionPrimer:        ~4KB
  ContextWindow:        ~12KB (assembled string)
  EmotionSnapshot:      ~1KB
  EvaluationList:       ~6KB (6 records)
  Analytics:            ~1KB
  Total per session:    ~76KB

At 500 concurrent sessions: 500 × 76KB ≈ 38MB
At 1000 concurrent sessions: ~76MB
Redis memory target: 512MB (leaves headroom for Pub/Sub and queue depth)
```

## High Availability

```
Development:  Single Redis instance (docker-compose)
Production:   Redis Sentinel (1 primary + 2 replicas)
Enterprise:   Redis Cluster (sharded across 3+ nodes)
Cloud:        AWS ElastiCache for Redis (managed, automatic failover)
```

## Alternatives Considered

- **In-process memory**: Rejected — no horizontal scaling, state lost on restart
- **PostgreSQL session store**: Rejected — 50ms+ latency for every turn vs sub-ms Redis
- **Memcached**: Rejected — no native Pub/Sub, no Streams, no persistence
- **Apache Kafka**: Rejected — operational complexity for audio streams; Redis Streams sufficient for this scale
- **DynamoDB**: Rejected — cloud-only, higher latency than Redis

## Consequences

- **Positive**: Stateless API workers scale horizontally without coordination
- **Positive**: Session survives server restarts (TTL longer than grace period)
- **Positive**: Audio pipeline decoupled from WS worker via Streams
- **Negative**: Redis becomes a critical dependency — must have HA in production
- **Negative**: Large sessions (20+ turns) approach 100KB per session — acceptable
- **Negative**: Serialization overhead — mitigated by using compact JSON schemas
