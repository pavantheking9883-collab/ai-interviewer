# WebSocket Standards

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Implementation:** Phase 3+

---

## Overview

WebSocket provides full-duplex communication for real-time voice interview sessions. Once connected, audio streams bidirectionally with minimal latency.

**Use Case:** Real-time voice interview (voice streaming, turn state updates, live feedback)

---

## Connection Lifecycle

### 1. Connection Establishment

```javascript
// Client initiates WebSocket connection
const ws = new WebSocket('wss://api.interview-platform.com/v1/ws/session/{session_id}?token={jwt_token}');
```

**URL Format:**
```
wss://{host}/v1/ws/session/{session_id}?token={jwt_token}
```

**Query Parameters:**
- `token`: JWT bearer token (same as REST API)
- `session_id`: UUID of the session (created via REST API first)

**Authentication Flow:**
1. Client creates session via REST: `POST /v1/sessions` → `session_id`
2. Client connects to WebSocket with `session_id` and JWT token
3. Server validates token and session ownership
4. Connection established or rejected

### 2. Connection Acceptance

Server responds with:
```json
{
  "event": "connection_established",
  "data": {
    "session_id": "uuid-here",
    "connection_id": "conn-uuid",
    "protocol_version": "1.0"
  },
  "timestamp": "2026-07-05T14:30:00Z"
}
```

### 3. Active Session

Bidirectional message flow (see Event Schema section below)

### 4. Connection Termination

**Graceful close:**
```json
{
  "event": "session_end",
  "data": {
    "reason": "interview_completed",
    "report_available": true
  }
}
```

**Server closes:** Status code `1000` (Normal Closure)

**Error close:**
- `1008` Policy Violation (invalid token, session expired)
- `1011` Server Error (internal error)
- `4001` Invalid Session ID
- `4003` Unauthorized (token invalid)
- `4004` Session Not Found
- `4005` Session Already Active (concurrent connection attempt)

---

## Message Format

### Envelope Structure

All WebSocket messages follow this envelope:

```json
{
  "event": "event_name",
  "data": { ... },
  "timestamp": "2026-07-05T14:30:00Z",
  "sequence": 42
}
```

**Fields:**
- `event`: Event type (see Event Registry below)
- `data`: Event-specific payload
- `timestamp`: ISO 8601 timestamp (server-generated)
- `sequence`: Monotonically increasing sequence number (optional, for ordering)

### Binary Messages

Audio data is sent as binary frames (not JSON):

**Client → Server (User Audio):**
```
[Binary Frame]
Opcode: 2 (Binary)
Payload: Raw PCM audio (16kHz, 16-bit, mono)
```

**Server → Client (AI Audio):**
```
[Binary Frame]
Opcode: 2 (Binary)
Payload: Raw PCM audio (24kHz, 16-bit, mono)
```

**Audio Format:**
- Encoding: PCM (uncompressed)
- Sample Rate: 16kHz (user input), 24kHz (AI output)
- Bit Depth: 16-bit
- Channels: Mono
- Chunk Size: 4096 bytes (~128ms at 16kHz)

---

## Event Registry

### Client → Server Events

#### 1. `audio_chunk`

**Description:** Stream user audio to server

**Format:** Binary frame (not JSON)

**Payload:** Raw PCM audio (16kHz, 16-bit, mono)

**Expected Rate:** ~8 chunks/second (4096 bytes each)

---

#### 2. `vad_speech_start`

**Description:** Client-side VAD detects speech start (optional, server-side VAD is primary)

```json
{
  "event": "vad_speech_start",
  "data": {
    "timestamp": "2026-07-05T14:30:00.123Z"
  }
}
```

---

#### 3. `vad_speech_end`

**Description:** Client-side VAD detects speech end

```json
{
  "event": "vad_speech_end",
  "data": {
    "timestamp": "2026-07-05T14:30:00.987Z",
    "duration_ms": 2340
  }
}
```

---

#### 4. `pause_session`

**Description:** User pauses interview

```json
{
  "event": "pause_session",
  "data": {
    "reason": "user_requested"
  }
}
```

---

#### 5. `resume_session`

**Description:** User resumes interview

```json
{
  "event": "resume_session",
  "data": {}
}
```

---

#### 6. `end_session`

**Description:** User ends interview

```json
{
  "event": "end_session",
  "data": {
    "reason": "user_ended"
  }
}
```

---

#### 7. `ping`

**Description:** Keepalive ping

```json
{
  "event": "ping",
  "data": {}
}
```

**Server responds with `pong`**

---

### Server → Client Events

#### 1. `connection_established`

**Description:** WebSocket connection successful

```json
{
  "event": "connection_established",
  "data": {
    "session_id": "uuid-here",
    "connection_id": "conn-uuid",
    "protocol_version": "1.0",
    "audio_config": {
      "input_sample_rate": 16000,
      "output_sample_rate": 24000,
      "input_channels": 1,
      "output_channels": 1,
      "chunk_size": 4096
    }
  },
  "timestamp": "2026-07-05T14:30:00Z"
}
```

---

#### 2. `session_started`

**Description:** Interview session started (first question incoming)

```json
{
  "event": "session_started",
  "data": {
    "session_id": "uuid-here",
    "interview_type": "technical",
    "difficulty": "medium"
  },
  "timestamp": "2026-07-05T14:30:00Z"
}
```

---

#### 3. `ai_turn_start`

**Description:** AI starts speaking (question or follow-up)

```json
{
  "event": "ai_turn_start",
  "data": {
    "turn_id": "turn-uuid",
    "turn_type": "question",
    "question_id": "q-uuid",
    "question_text": "Can you explain the difference between process and thread?"
  },
  "timestamp": "2026-07-05T14:30:00Z"
}
```

---

#### 4. `audio_chunk` (Server → Client)

**Description:** AI audio stream (binary frame)

**Format:** Binary frame

**Payload:** Raw PCM audio (24kHz, 16-bit, mono)

---

#### 5. `ai_turn_end`

**Description:** AI finished speaking

```json
{
  "event": "ai_turn_end",
  "data": {
    "turn_id": "turn-uuid",
    "audio_duration_ms": 4500
  },
  "timestamp": "2026-07-05T14:30:05Z"
}
```

---

#### 6. `vad_speech_detected`

**Description:** Server VAD detected speech start

```json
{
  "event": "vad_speech_detected",
  "data": {
    "timestamp": "2026-07-05T14:30:06.123Z"
  }
}
```

---

#### 7. `vad_silence_detected`

**Description:** Server VAD detected speech end (silence threshold exceeded)

```json
{
  "event": "vad_silence_detected",
  "data": {
    "timestamp": "2026-07-05T14:30:08.987Z",
    "speech_duration_ms": 2864
  }
}
```

---

#### 8. `transcription_partial`

**Description:** Partial transcription (streaming STT)

```json
{
  "event": "transcription_partial",
  "data": {
    "text": "I think the main difference is",
    "confidence": 0.87,
    "is_final": false
  },
  "timestamp": "2026-07-05T14:30:08Z"
}
```

---

#### 9. `transcription_final`

**Description:** Final transcription after silence detected

```json
{
  "event": "transcription_final",
  "data": {
    "text": "I think the main difference is that a process has its own memory space while threads share memory within the same process.",
    "confidence": 0.94,
    "duration_ms": 2864,
    "word_timestamps": [
      {"word": "I", "start": 0, "end": 120},
      {"word": "think", "start": 140, "end": 320}
    ]
  },
  "timestamp": "2026-07-05T14:30:09Z"
}
```

---

#### 10. `user_turn_processing`

**Description:** Server is processing user's answer (LLM generating response)

```json
{
  "event": "user_turn_processing",
  "data": {
    "turn_id": "turn-uuid",
    "status": "evaluating",
    "estimated_time_ms": 2000
  },
  "timestamp": "2026-07-05T14:30:09Z"
}
```

---

#### 11. `evaluation_preview`

**Description:** Quick evaluation score (before full feedback)

```json
{
  "event": "evaluation_preview",
  "data": {
    "turn_id": "turn-uuid",
    "score": 7.5,
    "dimensions": {
      "completeness": 8,
      "accuracy": 8,
      "clarity": 7
    }
  },
  "timestamp": "2026-07-05T14:30:10Z"
}
```

---

#### 12. `session_paused`

**Description:** Session paused

```json
{
  "event": "session_paused",
  "data": {
    "reason": "user_requested",
    "can_resume": true
  },
  "timestamp": "2026-07-05T14:30:11Z"
}
```

---

#### 13. `session_resumed`

**Description:** Session resumed

```json
{
  "event": "session_resumed",
  "data": {
    "paused_duration_ms": 45000
  },
  "timestamp": "2026-07-05T14:30:56Z"
}
```

---

#### 14. `session_end`

**Description:** Session ended

```json
{
  "event": "session_end",
  "data": {
    "reason": "interview_completed",
    "total_turns": 12,
    "duration_seconds": 1847,
    "report_available": true,
    "report_url": "/v1/sessions/uuid-here/report"
  },
  "timestamp": "2026-07-05T15:00:47Z"
}
```

---

#### 15. `error`

**Description:** Error occurred

```json
{
  "event": "error",
  "data": {
    "error_code": "STT_SERVICE_UNAVAILABLE",
    "message": "Speech-to-text service is temporarily unavailable",
    "severity": "recoverable",
    "retry_after_ms": 5000
  },
  "timestamp": "2026-07-05T14:30:15Z"
}
```

**Error Severities:**
- `recoverable`: Temporary error, client can retry
- `fatal`: Session must be terminated

---

#### 16. `pong`

**Description:** Keepalive response

```json
{
  "event": "pong",
  "data": {},
  "timestamp": "2026-07-05T14:30:20Z"
}
```

---

## State Machine

### Session States

```
┌───────────────┐
│  CONNECTING   │
└───────┬───────┘
        │
        ↓
┌───────────────┐
│   CONNECTED   │ ← connection_established
└───────┬───────┘
        │
        ↓
┌───────────────┐
│    STARTED    │ ← session_started
└───────┬───────┘
        │
        ↓
┌───────────────┐
│  AI_SPEAKING  │ ← ai_turn_start
└───────┬───────┘
        │
        ↓
┌───────────────┐
│ USER_SPEAKING │ ← vad_speech_detected
└───────┬───────┘
        │
        ↓
┌───────────────┐
│  PROCESSING   │ ← user_turn_processing
└───────┬───────┘
        │
        ├──→ AI_SPEAKING (next question)
        │
        └──→ PAUSED ← pause_session
                │
                └──→ STARTED (resume_session)
        
┌───────────────┐
│     ENDED     │ ← session_end
└───────────────┘
```

---

## Error Handling

### Transient Errors (Retry)

```json
{
  "event": "error",
  "data": {
    "error_code": "LLM_TIMEOUT",
    "message": "LLM provider timed out. Retrying...",
    "severity": "recoverable",
    "retry_attempt": 1,
    "max_retries": 3
  }
}
```

Client should wait and expect recovery.

### Fatal Errors (Disconnect)

```json
{
  "event": "error",
  "data": {
    "error_code": "SESSION_EXPIRED",
    "message": "Session has expired. Please create a new session.",
    "severity": "fatal"
  }
}
```

Server closes connection with status code `1008` (Policy Violation).

---

## Keepalive & Heartbeat

**Client → Server:**
- Send `ping` every 30 seconds

**Server → Client:**
- Respond with `pong` within 5 seconds
- If no `ping` received in 90 seconds, close connection (1001 Going Away)

---

## Reconnection Strategy

If connection drops unexpectedly:

1. **Client detects disconnect**
2. **Exponential backoff retry:**
   - Attempt 1: Immediate
   - Attempt 2: 1 second
   - Attempt 3: 2 seconds
   - Attempt 4: 4 seconds
   - Attempt 5: 8 seconds
   - Max: 30 seconds
3. **Use same `session_id` and fresh JWT token**
4. **Server resumes from last known state**

**Session continuity:**
- Server persists session state in Redis
- On reconnect, server sends last turn context
- Audio buffer before disconnect is lost (warn user)

---

## Performance Requirements

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| **Connection Latency** | <100ms | >500ms |
| **Message Latency (text)** | <50ms | >200ms |
| **Audio Latency (E2E)** | <300ms | >1000ms |
| **Concurrent Connections** | 10,000 | N/A |
| **Message Throughput** | 1,000 msg/s per connection | N/A |

---

## Security

### Authentication

- JWT token validated on connection
- Token refresh requires REST API call + reconnect
- No token = immediate close with `4003 Unauthorized`

### Rate Limiting

- Max 100 text messages/second per connection (prevents spam)
- Audio chunks unlimited (real-time voice)

### Message Size Limits

- Text messages: 64KB max
- Binary audio chunks: 8KB max

### Abuse Prevention

- Max connection duration: 2 hours (prevent zombie connections)
- Auto-disconnect if idle (no messages) for 10 minutes

---

## Testing Standards

### Unit Tests

```python
async def test_websocket_connection_success():
    async with websockets.connect(
        f"ws://localhost:8000/v1/ws/session/{session_id}?token={valid_token}"
    ) as ws:
        msg = await ws.recv()
        data = json.loads(msg)
        assert data["event"] == "connection_established"

async def test_websocket_invalid_token():
    with pytest.raises(websockets.exceptions.InvalidStatusCode) as exc:
        async with websockets.connect(
            f"ws://localhost:8000/v1/ws/session/{session_id}?token=invalid"
        ) as ws:
            pass
    assert exc.value.status_code == 4003
```

### Load Tests

Use `locust` or `artillery` to simulate:
- 1,000 concurrent connections
- 10 audio chunks/second per connection
- Validate latency remains <300ms at p95

---

## Monitoring

### Key Metrics (Prometheus)

```python
websocket_connections_active = Gauge("websocket_connections_active")
websocket_messages_sent_total = Counter("websocket_messages_sent_total", ["event_type"])
websocket_messages_received_total = Counter("websocket_messages_received_total", ["event_type"])
websocket_message_latency_seconds = Histogram("websocket_message_latency_seconds")
websocket_audio_latency_seconds = Histogram("websocket_audio_latency_seconds")
websocket_connection_duration_seconds = Histogram("websocket_connection_duration_seconds")
websocket_errors_total = Counter("websocket_errors_total", ["error_code"])
```

### Grafana Dashboards

1. **Connections Dashboard:**
   - Active connections (gauge)
   - Connection rate (connections/second)
   - Disconnection reasons (pie chart)

2. **Latency Dashboard:**
   - Audio latency (p50, p95, p99)
   - Message latency (p50, p95, p99)
   - Turn processing time

3. **Errors Dashboard:**
   - Error rate by code
   - Fatal vs recoverable errors
   - Top error messages

---

*WebSocket protocol prioritizes low latency, reliability, and clear state management.*
