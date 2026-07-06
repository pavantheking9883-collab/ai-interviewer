# ADR-0012: Authentication Strategy (JWT RS256 + Refresh Tokens)

**Status:** Accepted  
**Date:** 2026-07-05  

## Context

The platform serves real user data (resumes, interview recordings, performance reports). Authentication must be secure, scalable, and support both REST API and WebSocket connections. The WS constraint is critical: browsers cannot send custom headers during the WebSocket upgrade handshake.

## Decision

Implement **JWT RS256 asymmetric signing** with opaque refresh tokens and a short-lived WebSocket JWT.

## Token Architecture

| Token Type | Algorithm | TTL | Storage | Notes |
|---|---|---|---|---|
| Access Token | JWT RS256 | 15 minutes | Client memory only | Stateless; verified with public key |
| Refresh Token | Opaque UUID | 30 days | HttpOnly cookie OR secure storage | Stored as bcrypt hash in DB |
| WS JWT | JWT RS256 | 5 minutes | Client memory | Bound to `session_id` in claims |
| Reset Token | Opaque UUID | 1 hour | DB (hashed) | Deleted on use |

## Why RS256 (Asymmetric) vs HS256 (Symmetric)

| Concern | RS256 | HS256 |
|---|---|---|
| Multi-service verification | ✅ Public key only | ❌ Must share secret |
| Key rotation | ✅ JWKS endpoint | ⚠️ Coordinate rotation |
| Breach surface | ✅ Private key never leaves auth service | ❌ Shared secret everywhere |
| Performance | ⚠️ Slightly slower signing | ✅ Faster |

**Decision**: RS256. As the platform grows, STT workers and report workers verify tokens using the public key only — the signing secret never leaves the auth service.

## JWT Claims

```json
{
  "sub": "user_uuid",
  "email": "user@example.com",
  "jti": "unique_token_id",
  "type": "access",
  "iat": 1751723400,
  "exp": 1751724300
}
```

WS JWT adds: `"session_id": "uuid"` — server validates this matches the URL parameter.

## WebSocket Authentication Flow

Standard WS upgrade cannot carry `Authorization: Bearer` headers from browsers:

```
1. Client: POST /api/v1/interviews/{id}/ws-token
           Authorization: Bearer <access_token>
   Server: Validates access token, issues 5-min WS JWT bound to session_id

2. Client: ws://api/ws/interview/{id}?token=<ws_jwt>
   Server: Validates WS JWT before upgrade; rejects with HTTP 403 if invalid

3. WS JWT has:
   - 5-min TTL (short enough to be acceptable if intercepted)
   - session_id claim (cannot be reused for other sessions)
   - Single-use intent (server marks as used after first successful connection)
```

## Token Blacklist (Redis)

On logout or token rotation, the `jti` is stored in Redis with TTL matching token expiry:

```
Key: token:blacklist:{jti}    Value: "revoked"    TTL: remaining token TTL
```

Every refresh and protected WS upgrade checks blacklist FIRST. Blacklist check is O(1) Redis GET.

## Security Properties

1. **Short-lived access tokens** (15 min): Limits breach window without requiring server-side state
2. **Refresh token rotation**: Every refresh issues new pair; old refresh `jti` blacklisted
3. **bcrypt refresh token hashing**: Raw refresh token never stored; DB compromise doesn't expose tokens
4. **Account lockout**: 10 failed logins within 30 min → 15-min lockout (stored in Redis)
5. **Rate limiting**: 5 failed auth attempts per 15 min per IP → exponential backoff response

## Consequences

- **Positive**: Access tokens stateless — verifiable at any service with public key
- **Positive**: Refresh token rotation limits replay attack window
- **Positive**: WS JWT solves the browser header limitation cleanly
- **Negative**: RS256 key management requires secure secret manager in production
- **Negative**: Token blacklist adds one Redis read per protected request — acceptable at our scale
