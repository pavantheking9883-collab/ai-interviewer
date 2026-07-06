# API Standards

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Implementation:** Phase 2+

---

## REST API Standards

### Base URL Structure

```
https://api.interview-platform.com/v1/{resource}
```

**Version prefix:** `/v1` — allows breaking changes in `/v2` without migration

### HTTP Methods

| Method | Use Case | Idempotent | Example |
|--------|----------|------------|---------|
| `GET` | Retrieve resource(s) | ✅ Yes | `GET /v1/sessions/{id}` |
| `POST` | Create resource | ❌ No | `POST /v1/sessions` |
| `PUT` | Replace resource (full) | ✅ Yes | `PUT /v1/users/{id}` |
| `PATCH` | Update resource (partial) | ❌ No | `PATCH /v1/sessions/{id}/pause` |
| `DELETE` | Delete resource | ✅ Yes | `DELETE /v1/sessions/{id}` |

**Rules:**
- Use `POST` for non-idempotent actions (create, start, submit)
- Use `PATCH` for state transitions (pause, resume, end)
- Use `PUT` only when replacing entire resource
- Never use `GET` for mutations

---

## Endpoint Naming

### Collection Endpoints

```
GET    /v1/sessions             # List sessions (paginated)
POST   /v1/sessions             # Create new session
GET    /v1/sessions/{id}        # Retrieve specific session
PATCH  /v1/sessions/{id}        # Update session
DELETE /v1/sessions/{id}        # Delete session
```

### Sub-resource Endpoints

```
GET    /v1/sessions/{id}/turns           # List turns in session
POST   /v1/sessions/{id}/turns           # Add turn to session
GET    /v1/sessions/{id}/report          # Get session report
POST   /v1/sessions/{id}/feedback        # Submit feedback
```

### Action Endpoints (Non-CRUD)

Use verbs for actions that don't map to CRUD:

```
POST   /v1/sessions/{id}/start           # Start session
POST   /v1/sessions/{id}/pause           # Pause session
POST   /v1/sessions/{id}/resume          # Resume session
POST   /v1/sessions/{id}/end             # End session
POST   /v1/auth/login                    # Login
POST   /v1/auth/refresh                  # Refresh token
POST   /v1/auth/logout                   # Logout
POST   /v1/resumes/parse                 # Parse resume
```

**Naming Rules:**
- Use plural nouns for collections (`/sessions`, not `/session`)
- Use lowercase with hyphens for multi-word resources (`/job-descriptions`)
- Actions use verbs (`/start`, `/pause`, `/submit`)
- No trailing slashes

---

## Request Standards

### Content Type

```http
Content-Type: application/json
```

All request bodies MUST be JSON (except file uploads: `multipart/form-data`)

### Request Headers

```http
Authorization: Bearer <jwt_token>        # Required for authenticated endpoints
X-Request-ID: <uuid>                     # Optional; auto-generated if missing
X-Client-Version: 1.2.0                  # Client app version
Content-Type: application/json
Accept: application/json
```

### Request Body Schema

```json
{
  "interview_type": "technical",
  "job_description": "Senior Backend Engineer...",
  "resume_id": "uuid-here",
  "difficulty": "medium"
}
```

**Rules:**
- Use `snake_case` for JSON keys
- All required fields MUST be documented in OpenAPI spec
- Validate input with Pydantic models
- Maximum request size: 10MB (except file uploads: 50MB)

### File Uploads

```http
POST /v1/resumes/upload
Content-Type: multipart/form-data

--boundary
Content-Disposition: form-data; name="file"; filename="resume.pdf"
Content-Type: application/pdf

<binary data>
--boundary
Content-Disposition: form-data; name="user_id"

uuid-here
--boundary--
```

---

## Response Standards

### Success Response Structure

```json
{
  "success": true,
  "data": {
    "session_id": "uuid-here",
    "status": "in_progress",
    "created_at": "2026-07-05T14:30:00Z"
  },
  "meta": {
    "request_id": "uuid-here",
    "timestamp": "2026-07-05T14:30:00Z",
    "version": "v1"
  }
}
```

**Response Fields:**
- `success`: Boolean indicating success
- `data`: Payload (object, array, or null)
- `meta`: Metadata (request ID, timestamp, version)

### Error Response Structure

```json
{
  "success": false,
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "Session with ID abc123 not found",
    "details": {
      "session_id": "abc123",
      "user_id": "uuid-here"
    }
  },
  "meta": {
    "request_id": "uuid-here",
    "timestamp": "2026-07-05T14:30:00Z",
    "version": "v1"
  }
}
```

**Error Fields:**
- `error.code`: Machine-readable error code (SCREAMING_SNAKE_CASE)
- `error.message`: Human-readable error message
- `error.details`: Optional additional context

### HTTP Status Codes

| Status | Meaning | Use Case |
|--------|---------|----------|
| `200 OK` | Success | Successful GET, PUT, PATCH, DELETE |
| `201 Created` | Created | Successful POST creating resource |
| `202 Accepted` | Accepted | Async operation started (e.g., resume parsing) |
| `204 No Content` | Success (no body) | DELETE with no response body |
| `400 Bad Request` | Invalid input | Validation errors, malformed JSON |
| `401 Unauthorized` | Not authenticated | Missing/invalid token |
| `403 Forbidden` | Not authorized | Valid token, insufficient permissions |
| `404 Not Found` | Resource missing | Session/user not found |
| `409 Conflict` | State conflict | Session already started, duplicate email |
| `422 Unprocessable Entity` | Validation failed | Pydantic validation errors |
| `429 Too Many Requests` | Rate limited | Exceeded rate limit |
| `500 Internal Server Error` | Server error | Unhandled exception |
| `503 Service Unavailable` | Service down | LLM provider timeout, DB unavailable |

### Pagination

```http
GET /v1/sessions?page=2&page_size=20&sort=-created_at
```

Response:
```json
{
  "success": true,
  "data": [
    {"session_id": "uuid1", ...},
    {"session_id": "uuid2", ...}
  ],
  "meta": {
    "pagination": {
      "page": 2,
      "page_size": 20,
      "total_items": 156,
      "total_pages": 8,
      "has_next": true,
      "has_prev": true
    },
    "request_id": "uuid-here",
    "timestamp": "2026-07-05T14:30:00Z"
  }
}
```

**Pagination Rules:**
- Default `page_size`: 20
- Maximum `page_size`: 100
- Sort format: `-field` (descending), `+field` (ascending)
- Use cursor-based pagination for real-time feeds (future)

### Filtering

```http
GET /v1/sessions?status=completed&interview_type=technical&created_after=2026-07-01
```

**Filter Rules:**
- Use query parameters for filters
- Support common operators: `eq`, `ne`, `gt`, `lt`, `in`, `like`
- Document all supported filters in OpenAPI spec

---

## Authentication

### JWT Bearer Token

```http
Authorization: Bearer <jwt_token>
```

**Token Structure:**
```json
{
  "sub": "user-uuid",
  "email": "user@example.com",
  "role": "user",
  "exp": 1720195800,
  "iat": 1720192200
}
```

**Token Lifecycle:**
- Access token TTL: 15 minutes
- Refresh token TTL: 7 days
- Refresh via `POST /v1/auth/refresh`

### Public Endpoints (No Auth Required)

```
POST /v1/auth/register
POST /v1/auth/login
POST /v1/auth/refresh
GET  /v1/health
GET  /v1/health/liveness
GET  /v1/health/readiness
```

### Protected Endpoints

All other endpoints require `Authorization: Bearer <token>`

---

## Rate Limiting

| Tier | Requests/Minute | Burst |
|------|-----------------|-------|
| **Anonymous** | 20 | 5 |
| **Authenticated** | 100 | 20 |
| **Premium** | 500 | 50 |

Rate limit headers:
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1720192260
```

429 Response:
```json
{
  "success": false,
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Rate limit exceeded. Retry after 45 seconds.",
    "details": {
      "limit": 100,
      "window": 60,
      "retry_after": 45
    }
  }
}
```

---

## Versioning Strategy

### URL Versioning (Current)

```
/v1/sessions
/v2/sessions  # Breaking changes in v2
```

**Breaking changes requiring new version:**
- Removing fields from response
- Changing field types
- Renaming fields
- Changing authentication mechanism

**Non-breaking changes (same version):**
- Adding optional fields
- Adding new endpoints
- Adding optional query parameters

### Deprecation Process

1. Announce deprecation 6 months in advance
2. Add `Deprecation` header to deprecated endpoints:
   ```http
   Deprecation: Sat, 1 Jan 2027 00:00:00 GMT
   Sunset: Sat, 1 Jul 2027 00:00:00 GMT
   Link: </v2/sessions>; rel="successor-version"
   ```
3. Document in changelog and API docs
4. Sunset after 12 months minimum

---

## CORS Configuration

```python
# Allowed origins (production)
ALLOWED_ORIGINS = [
    "https://interview-platform.com",
    "https://app.interview-platform.com",
]

# Development
if settings.ENVIRONMENT == "dev":
    ALLOWED_ORIGINS.append("http://localhost:*")

# CORS headers
Access-Control-Allow-Origin: <origin>
Access-Control-Allow-Methods: GET, POST, PUT, PATCH, DELETE, OPTIONS
Access-Control-Allow-Headers: Authorization, Content-Type, X-Request-ID
Access-Control-Max-Age: 86400  # 24 hours
```

---

## OpenAPI Documentation

### Auto-generated Docs

```
GET /docs           # Swagger UI
GET /redoc          # ReDoc UI
GET /openapi.json   # OpenAPI 3.1 spec
```

### Endpoint Documentation Example

```python
@router.post(
    "/sessions",
    response_model=SessionCreateResponse,
    status_code=201,
    summary="Create new interview session",
    description="Creates a new interview session with specified configuration",
    responses={
        201: {"description": "Session created successfully"},
        400: {"description": "Invalid input"},
        401: {"description": "Unauthorized"},
        422: {"description": "Validation error"}
    },
    tags=["Sessions"]
)
async def create_session(
    request: SessionCreateRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Create a new interview session.
    
    - **interview_type**: Type of interview (technical, behavioral, hr)
    - **difficulty**: Difficulty level (easy, medium, hard)
    - **job_description**: Optional job description for context
    - **resume_id**: Optional resume ID for resume-based interview
    """
    ...
```

---

## Error Codes Registry

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| `VALIDATION_ERROR` | 422 | Pydantic validation failed |
| `SESSION_NOT_FOUND` | 404 | Session ID not found |
| `SESSION_ALREADY_STARTED` | 409 | Cannot start already-started session |
| `INVALID_TOKEN` | 401 | JWT token invalid/expired |
| `INSUFFICIENT_PERMISSIONS` | 403 | User lacks required role |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
| `LLM_PROVIDER_UNAVAILABLE` | 503 | LLM provider timeout/error |
| `STT_SERVICE_UNAVAILABLE` | 503 | STT service unavailable |
| `TTS_SERVICE_UNAVAILABLE` | 503 | TTS service unavailable |
| `RESUME_PARSE_FAILED` | 422 | Resume parsing failed |
| `INVALID_AUDIO_FORMAT` | 400 | Audio format not supported |
| `AUDIO_TOO_LONG` | 400 | Audio exceeds max duration |
| `CONCURRENT_SESSION_LIMIT` | 409 | User has max concurrent sessions |

---

## Testing Standards

### Unit Tests for Endpoints

```python
async def test_create_session_success():
    response = await client.post(
        "/v1/sessions",
        json={"interview_type": "technical", "difficulty": "medium"},
        headers={"Authorization": f"Bearer {valid_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert "session_id" in data["data"]

async def test_create_session_unauthorized():
    response = await client.post(
        "/v1/sessions",
        json={"interview_type": "technical"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"
```

### Contract Tests

Use Pact or Dredd to validate OpenAPI spec matches implementation

---

## Performance Requirements

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| **API Response Time (p95)** | <200ms | >500ms |
| **API Response Time (p99)** | <500ms | >1000ms |
| **Throughput** | 500 req/s | <100 req/s |
| **Error Rate** | <0.1% | >1% |

---

*API design prioritizes consistency, discoverability, and developer experience.*
