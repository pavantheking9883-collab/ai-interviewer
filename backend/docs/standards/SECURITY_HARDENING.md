# Security Hardening

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Phase:** 0+1 Hardening

---

## Security Principles

1. **Defense in Depth**: Multiple security layers (authentication, authorization, encryption, validation)
2. **Least Privilege**: Users/services get minimum required permissions
3. **Secure by Default**: Security controls enabled out-of-the-box
4. **Fail Securely**: Security failures deny access (not grant it)
5. **Zero Trust**: Verify every request, never assume trust

---

## Authentication

### JWT RS256 (Asymmetric)

**Why RS256 over HS256:**
- Public key verification without secret distribution
- Key rotation without service restart
- Separate signing (private key) and verification (public key) responsibilities

```python
# app/core/security/jwt.py

from jose import jwt, JWTError
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

class JWTManager:
    def __init__(self, private_key_path: str, public_key_path: str):
        with open(private_key_path, "rb") as f:
            self.private_key = serialization.load_pem_private_key(
                f.read(),
                password=None,
                backend=default_backend()
            )
        
        with open(public_key_path, "rb") as f:
            self.public_key = f.read()
    
    def create_access_token(self, user_id: str, email: str, role: str) -> str:
        payload = {
            "sub": user_id,
            "email": email,
            "role": role,
            "type": "access",
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(minutes=15),
            "jti": str(uuid.uuid4())  # JWT ID for revocation
        }
        return jwt.encode(payload, self.private_key, algorithm="RS256")
    
    def create_refresh_token(self, user_id: str) -> str:
        payload = {
            "sub": user_id,
            "type": "refresh",
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(days=7),
            "jti": str(uuid.uuid4())
        }
        return jwt.encode(payload, self.private_key, algorithm="RS256")
    
    def verify_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(
                token,
                self.public_key,
                algorithms=["RS256"],
                options={"verify_exp": True, "verify_iat": True}
            )
            
            # Check token revocation (Redis blacklist)
            if await self.is_token_revoked(payload["jti"]):
                raise JWTError("Token has been revoked")
            
            return payload
        except JWTError as e:
            logger.warning("JWT verification failed", error=str(e))
            raise
```

### Token Lifecycle

| Token Type | TTL | Storage | Rotation |
|------------|-----|---------|----------|
| **Access Token** | 15 minutes | Memory (never localStorage) | Refresh via refresh token |
| **Refresh Token** | 7 days | HttpOnly cookie (secure, SameSite=Strict) | Rotate on use |

### Token Revocation

Store revoked tokens in Redis with TTL matching token expiration:

```python
async def revoke_token(jti: str, exp: datetime):
    ttl = int((exp - datetime.utcnow()).total_seconds())
    await redis.setex(f"revoked_token:{jti}", ttl, "1")

async def is_token_revoked(jti: str) -> bool:
    return await redis.exists(f"revoked_token:{jti}")
```

---

## Authorization

### Role-Based Access Control (RBAC)

```python
from enum import Enum

class Role(str, Enum):
    USER = "user"          # Regular user
    PREMIUM = "premium"    # Paid tier user
    ADMIN = "admin"        # Platform admin
    MODERATOR = "moderator"  # Content moderator

class Permission(str, Enum):
    # Session permissions
    SESSION_CREATE = "session:create"
    SESSION_READ_OWN = "session:read:own"
    SESSION_READ_ALL = "session:read:all"
    SESSION_UPDATE_OWN = "session:update:own"
    SESSION_DELETE_OWN = "session:delete:own"
    SESSION_DELETE_ALL = "session:delete:all"
    
    # User permissions
    USER_READ_OWN = "user:read:own"
    USER_UPDATE_OWN = "user:update:own"
    USER_READ_ALL = "user:read:all"
    USER_UPDATE_ALL = "user:update:all"
    USER_DELETE_ALL = "user:delete:all"
    
    # Admin permissions
    ADMIN_DASHBOARD = "admin:dashboard"
    ADMIN_ANALYTICS = "admin:analytics"

# Role → Permissions mapping
ROLE_PERMISSIONS = {
    Role.USER: [
        Permission.SESSION_CREATE,
        Permission.SESSION_READ_OWN,
        Permission.SESSION_UPDATE_OWN,
        Permission.SESSION_DELETE_OWN,
        Permission.USER_READ_OWN,
        Permission.USER_UPDATE_OWN,
    ],
    Role.PREMIUM: [
        # All USER permissions +
        *ROLE_PERMISSIONS[Role.USER],
        # Premium-specific permissions (future: unlimited sessions, advanced analytics)
    ],
    Role.ADMIN: [
        # All permissions
        *[p for p in Permission]
    ],
}
```

### Permission Enforcement

```python
from fastapi import Depends, HTTPException, status

def require_permission(permission: Permission):
    async def permission_checker(current_user: User = Depends(get_current_user)):
        if permission not in ROLE_PERMISSIONS.get(current_user.role, []):
            logger.warning(
                "Permission denied",
                user_id=current_user.id,
                required_permission=permission,
                user_role=current_user.role
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission}"
            )
        return current_user
    return permission_checker

# Usage
@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: User = Depends(require_permission(Permission.SESSION_DELETE_OWN))
):
    # Verify user owns this session
    session = await session_repo.get(session_id)
    if session.user_id != current_user.id and current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to delete this session")
    
    await session_repo.delete(session_id)
```

---

## Input Validation

### Pydantic Models (Primary Defense)

```python
from pydantic import BaseModel, Field, validator, constr, EmailStr
import re

class SessionCreateRequest(BaseModel):
    interview_type: Literal["technical", "behavioral", "hr"]
    difficulty: Literal["easy", "medium", "hard"]
    job_description: constr(max_length=10000) | None = None  # Length limit
    resume_id: UUID | None = None
    
    @validator("job_description")
    def validate_job_description(cls, v):
        if v and len(v.strip()) == 0:
            raise ValueError("Job description cannot be empty")
        return v

class UserRegisterRequest(BaseModel):
    email: EmailStr  # Built-in email validation
    password: constr(min_length=8, max_length=128)
    name: constr(min_length=1, max_length=100)
    
    @validator("password")
    def validate_password_strength(cls, v):
        # Enforce password complexity
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v
```

### SQL Injection Prevention

**Use parameterized queries ALWAYS:**

```python
# ✅ CORRECT (SQLAlchemy ORM)
result = await session.execute(
    select(User).where(User.email == email)
)

# ✅ CORRECT (SQLAlchemy Core with parameters)
result = await session.execute(
    text("SELECT * FROM users WHERE email = :email"),
    {"email": email}
)

# ❌ WRONG (String interpolation — SQL INJECTION RISK)
result = await session.execute(
    text(f"SELECT * FROM users WHERE email = '{email}'")  # NEVER DO THIS
)
```

### NoSQL Injection Prevention (Redis)

```python
# Sanitize Redis keys
def sanitize_redis_key(key: str) -> str:
    # Allow only alphanumeric + hyphen + underscore + colon
    if not re.match(r"^[a-zA-Z0-9_:.-]+$", key):
        raise ValueError(f"Invalid Redis key: {key}")
    return key

# Usage
session_key = sanitize_redis_key(f"session:{session_id}")
```

---

## XSS Prevention

### Content Security Policy (CSP)

```python
# app/api/v1/middleware/security.py

from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        
        # Content Security Policy
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self' wss://api.interview-platform.com; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
        
        # Other security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        return response
```

### Output Sanitization

API responses are JSON-encoded (automatic escaping), but for any HTML rendering:

```python
import bleach

def sanitize_html(text: str) -> str:
    """Remove all HTML tags except safe ones."""
    allowed_tags = ["b", "i", "u", "em", "strong", "a"]
    allowed_attrs = {"a": ["href", "title"]}
    return bleach.clean(text, tags=allowed_tags, attributes=allowed_attrs)
```

---

## CSRF Protection

### Double-Submit Cookie Pattern

```python
# On login, set CSRF token
@router.post("/auth/login")
async def login(response: Response, credentials: LoginRequest):
    # ... authenticate user
    
    # Generate CSRF token
    csrf_token = secrets.token_urlsafe(32)
    
    # Store in Redis (tied to session)
    await redis.setex(f"csrf:{session_id}", 900, csrf_token)  # 15 min TTL
    
    # Set as httpOnly cookie
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=True,
        secure=True,
        samesite="strict"
    )
    
    return {"access_token": access_token, "csrf_token": csrf_token}

# Validate CSRF on state-changing operations
@router.post("/sessions")
async def create_session(
    request: Request,
    session_data: SessionCreateRequest,
    current_user: User = Depends(get_current_user)
):
    # Extract CSRF token from header
    csrf_token_header = request.headers.get("X-CSRF-Token")
    csrf_token_cookie = request.cookies.get("csrf_token")
    
    if not csrf_token_header or csrf_token_header != csrf_token_cookie:
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    
    # Verify token in Redis
    stored_token = await redis.get(f"csrf:{current_user.session_id}")
    if not stored_token or stored_token.decode() != csrf_token_header:
        raise HTTPException(status_code=403, detail="Invalid CSRF token")
    
    # ... create session
```

---

## Rate Limiting

### Token Bucket Algorithm (Redis)

```python
# app/core/security/rate_limiter.py

import time

class RateLimiter:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def check_rate_limit(
        self,
        key: str,
        max_requests: int,
        window_seconds: int
    ) -> tuple[bool, int]:
        """
        Check if request is within rate limit.
        Returns: (is_allowed, remaining_requests)
        """
        current_time = int(time.time())
        window_start = current_time - window_seconds
        
        # Use sorted set with timestamps as scores
        pipe = self.redis.pipeline()
        
        # Remove old requests outside window
        pipe.zremrangebyscore(f"ratelimit:{key}", 0, window_start)
        
        # Count requests in current window
        pipe.zcard(f"ratelimit:{key}")
        
        # Add current request
        pipe.zadd(f"ratelimit:{key}", {str(current_time): current_time})
        
        # Set expiration
        pipe.expire(f"ratelimit:{key}", window_seconds)
        
        results = await pipe.execute()
        request_count = results[1]
        
        is_allowed = request_count < max_requests
        remaining = max(0, max_requests - request_count - 1)
        
        return is_allowed, remaining

# Middleware
class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        rate_limiter = request.app.state.rate_limiter
        
        # Identify user (by token if authenticated, by IP if not)
        user_id = getattr(request.state, "user_id", None)
        identifier = user_id or request.client.host
        
        # Different limits based on auth status
        if user_id:
            max_requests, window = 100, 60  # 100 req/min for authenticated
        else:
            max_requests, window = 20, 60   # 20 req/min for anonymous
        
        is_allowed, remaining = await rate_limiter.check_rate_limit(
            identifier, max_requests, window
        )
        
        if not is_allowed:
            logger.warning(
                "Rate limit exceeded",
                identifier=identifier,
                max_requests=max_requests,
                window_seconds=window
            )
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "retry_after": window
                },
                headers={
                    "X-RateLimit-Limit": str(max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + window),
                    "Retry-After": str(window)
                }
            )
        
        response = await call_next(request)
        
        # Add rate limit headers to successful responses
        response.headers["X-RateLimit-Limit"] = str(max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + window)
        
        return response
```

---

## Secrets Management

### Environment Variables (Development)

```bash
# .env (NEVER commit to Git — add to .gitignore)
DATABASE_URL=postgresql://user:password@localhost:5432/interview_db
REDIS_URL=redis://localhost:6379/0
JWT_PRIVATE_KEY_PATH=/secrets/jwt_private.pem
JWT_PUBLIC_KEY_PATH=/secrets/jwt_public.pem
GEMINI_API_KEY=sk-abc123...
```

### AWS Secrets Manager (Production)

```python
# app/core/security/secrets.py

import boto3
import json

class SecretsManager:
    def __init__(self):
        self.client = boto3.client('secretsmanager', region_name='us-east-1')
        self._cache = {}
    
    def get_secret(self, secret_name: str) -> dict:
        if secret_name in self._cache:
            return self._cache[secret_name]
        
        try:
            response = self.client.get_secret_value(SecretId=secret_name)
            secret = json.loads(response['SecretString'])
            self._cache[secret_name] = secret
            return secret
        except Exception as e:
            logger.error(f"Failed to retrieve secret {secret_name}", error=str(e))
            raise

# Usage
secrets_manager = SecretsManager()
db_creds = secrets_manager.get_secret("prod/interview-platform/db")
gemini_key = secrets_manager.get_secret("prod/interview-platform/gemini-api-key")
```

### Secret Rotation

**Automated rotation every 90 days:**

```python
# Lambda function triggered by AWS Secrets Manager rotation schedule
def rotate_secret(event, context):
    secret_id = event['SecretId']
    token = event['ClientRequestToken']
    step = event['Step']
    
    if step == "createSecret":
        # Generate new credentials
        new_password = generate_secure_password()
        # Store as AWSPENDING version
        secrets_client.put_secret_value(
            SecretId=secret_id,
            ClientRequestToken=token,
            SecretString=json.dumps({"password": new_password}),
            VersionStages=['AWSPENDING']
        )
    
    elif step == "setSecret":
        # Update database with new password
        # ...
    
    elif step == "testSecret":
        # Verify new password works
        # ...
    
    elif step == "finishSecret":
        # Promote AWSPENDING to AWSCURRENT
        secrets_client.update_secret_version_stage(
            SecretId=secret_id,
            VersionStage='AWSCURRENT',
            MoveToVersionId=token,
            RemoveFromVersionId=get_current_version(secret_id)
        )
```

---

## Encryption

### Data at Rest

**Database:** Enable PostgreSQL encryption (AWS RDS: encrypted EBS volumes)

```sql
-- Sensitive columns use pgcrypto
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Encrypt resume content
INSERT INTO resumes (id, user_id, content_encrypted)
VALUES (
    uuid_generate_v4(),
    'user-uuid',
    pgp_sym_encrypt('resume text here', 'encryption-key')
);

-- Decrypt on read
SELECT pgp_sym_decrypt(content_encrypted, 'encryption-key') as content
FROM resumes WHERE id = 'resume-uuid';
```

**Application-level encryption (for highly sensitive data):**

```python
from cryptography.fernet import Fernet

class EncryptionService:
    def __init__(self, key: bytes):
        self.fernet = Fernet(key)
    
    def encrypt(self, plaintext: str) -> str:
        return self.fernet.encrypt(plaintext.encode()).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        return self.fernet.decrypt(ciphertext.encode()).decode()
```

### Data in Transit

**TLS 1.3 (enforced):**

```python
# Nginx configuration (frontend to backend)
server {
    listen 443 ssl http2;
    ssl_protocols TLSv1.3;
    ssl_ciphers 'TLS_AES_128_GCM_SHA256:TLS_AES_256_GCM_SHA384';
    ssl_prefer_server_ciphers on;
    
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
}
```

**WebSocket TLS (wss://):**

```javascript
const ws = new WebSocket('wss://api.interview-platform.com/v1/ws/session/...');
```

---

## Security Monitoring

### Metrics to Track

```python
# Prometheus metrics
failed_login_attempts_total = Counter("failed_login_attempts_total", ["ip_address"])
successful_login_total = Counter("successful_login_total")
authorization_denied_total = Counter("authorization_denied_total", ["resource", "permission"])
csrf_validation_failures_total = Counter("csrf_validation_failures_total")
rate_limit_exceeded_total = Counter("rate_limit_exceeded_total", ["identifier_type"])
jwt_verification_failures_total = Counter("jwt_verification_failures_total", ["reason"])
```

### Alerts

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| **Failed Login Spike** | >50 failed logins/min | Warning | Investigate, potential brute force |
| **Authorization Denied Spike** | >100 denials/min | Warning | Check for misconfiguration or attack |
| **CSRF Failures** | >10 CSRF failures/min | Critical | Potential CSRF attack |
| **JWT Verification Failures** | >50 failures/min | Warning | Expired tokens or forged tokens |
| **Rate Limit Exceeded (Single IP)** | Single IP hitting limit | Info | Normal, but log for forensics |

---

## Dependency Security

### Automated Vulnerability Scanning

```yaml
# .github/workflows/security-scan.yml
name: Security Scan

on: [push, pull_request]

jobs:
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Run Safety (Python dependency scanner)
        run: |
          pip install safety
          safety check --json
      
      - name: Run Bandit (Python code scanner)
        run: |
          pip install bandit
          bandit -r app/ -f json -o bandit-report.json
      
      - name: Run Trivy (Container scanner)
        run: |
          docker run --rm -v $(pwd):/src aquasec/trivy:latest fs /src
```

### Dependency Pinning

```txt
# requirements.txt (pin exact versions)
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
sqlalchemy==2.0.23
```

### Regular Updates

**Monthly security update schedule:**
1. Review CVE reports
2. Update dependencies with security patches
3. Run full test suite
4. Deploy to staging → production

---

## Incident Response

### Security Incident Playbook

**Phase 1: Detection**
- Alert triggered (failed logins, CSRF spike, etc.)
- On-call engineer notified

**Phase 2: Containment**
- Identify affected systems/users
- Revoke compromised tokens
- Block malicious IPs (temporarily)
- Enable circuit breakers if needed

**Phase 3: Investigation**
- Review logs (correlation ID tracing)
- Identify attack vector
- Determine blast radius (how many users affected)

**Phase 4: Remediation**
- Patch vulnerability
- Reset compromised credentials
- Deploy fix to production

**Phase 5: Post-Mortem**
- Document incident timeline
- Update security controls
- Notify affected users (if required by law)

---

## Compliance

### GDPR Compliance

**Right to Access:** Users can export all their data via `/v1/users/me/export`

**Right to Deletion:** Users can delete account via `/v1/users/me/delete` (hard delete after 30-day grace period)

**Data Minimization:** Only collect necessary data (no tracking beyond session analytics)

**Consent:** Users explicitly consent to data processing during registration

### SOC 2 Type II (Future)

Prepare for SOC 2 audit by:
- Comprehensive logging (all data access logged)
- Access control matrix (RBAC documented)
- Encryption at rest and in transit
- Incident response procedures
- Regular security training

---

## Security Checklist (Pre-Production)

- [ ] JWT uses RS256 (not HS256)
- [ ] Private keys stored securely (Secrets Manager, not .env)
- [ ] All endpoints require authentication (except public health checks)
- [ ] Authorization enforced with RBAC
- [ ] Input validation with Pydantic on all endpoints
- [ ] SQL injection prevention (parameterized queries only)
- [ ] XSS prevention (CSP headers, no innerHTML rendering)
- [ ] CSRF protection on state-changing operations
- [ ] Rate limiting enabled (per-user and per-IP)
- [ ] TLS 1.3 enforced (no TLS 1.2 or below)
- [ ] Security headers configured (CSP, X-Frame-Options, HSTS)
- [ ] Secrets rotated regularly (90-day cycle)
- [ ] Dependency scanning in CI/CD (Safety, Bandit, Trivy)
- [ ] Security monitoring alerts configured
- [ ] Incident response playbook documented
- [ ] Penetration testing completed (OWASP Top 10)
- [ ] GDPR compliance validated (data export/deletion endpoints)

---

*Security is not a feature; it's a foundation. Build it from day one.*
