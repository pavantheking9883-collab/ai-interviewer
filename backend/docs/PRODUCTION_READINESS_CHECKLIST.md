# Production Readiness Checklist

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Date:** July 5, 2026 | **Phase:** Pre-Production Gate

---

## How to Use This Checklist

This checklist is a **mandatory gate** before any production deployment. Each phase team lead signs off their section. A release is blocked until all items marked **[REQUIRED]** are checked.

Items marked **[RECOMMENDED]** are best-practice but do not block the release. Items marked **[FUTURE]** are tracked for post-MVP delivery.

---

## Section 1: Architecture & Code Quality

### 1.1 Architecture Compliance

- [ ] **[REQUIRED]** `python scripts/validate_architecture.py` exits with score ≥95/100
- [ ] **[REQUIRED]** No circular dependencies detected
- [ ] **[REQUIRED]** Domain layer contains zero FastAPI/SQLAlchemy/Redis imports
- [ ] **[REQUIRED]** All LLM interactions go through `ILLMProvider` abstraction (never call Gemini SDK directly from domain)
- [ ] **[REQUIRED]** All STT interactions go through `ISTTService` abstraction
- [ ] **[REQUIRED]** All TTS interactions go through `ITTSService` abstraction
- [ ] **[REQUIRED]** Interview orchestrator has no direct database imports
- [ ] **[RECOMMENDED]** All public interfaces have docstrings

### 1.2 Code Quality

- [ ] **[REQUIRED]** `ruff check app/ tests/` — zero errors
- [ ] **[REQUIRED]** `black --check app/ tests/` — code is formatted
- [ ] **[REQUIRED]** `mypy app/` — zero type errors (strict mode)
- [ ] **[REQUIRED]** No `print()` statements in production code (use structlog)
- [ ] **[REQUIRED]** No hardcoded secrets, API keys, or passwords in source code
- [ ] **[REQUIRED]** No `TODO` comments in critical path code (non-critical TODOs tracked in GitHub Issues)
- [ ] **[RECOMMENDED]** Cyclomatic complexity <10 for all functions

### 1.3 Dependency Management

- [ ] **[REQUIRED]** All dependencies pinned to exact versions in `requirements.txt`
- [ ] **[REQUIRED]** `safety check` — zero known vulnerabilities
- [ ] **[REQUIRED]** `bandit -r app/` — zero HIGH or CRITICAL severity issues
- [ ] **[REQUIRED]** `trivy image interview-backend:latest` — zero CRITICAL vulnerabilities
- [ ] **[RECOMMENDED]** Dependency count minimized (no unused packages)

---

## Section 2: Testing

### 2.1 Unit Tests

- [ ] **[REQUIRED]** All unit tests pass: `pytest tests/unit/ -v`
- [ ] **[REQUIRED]** Code coverage ≥80%: `pytest --cov=app --cov-fail-under=80`
- [ ] **[REQUIRED]** Interview Orchestrator fully unit tested
- [ ] **[REQUIRED]** Decision Engine fully unit tested
- [ ] **[REQUIRED]** Scoring Engine fully unit tested
- [ ] **[REQUIRED]** Feedback Engine fully unit tested
- [ ] **[REQUIRED]** Prompt Builder fully unit tested
- [ ] **[REQUIRED]** LLM provider adapter unit tested with mocks
- [ ] **[REQUIRED]** STT service adapter unit tested with mocks
- [ ] **[REQUIRED]** TTS service adapter unit tested with mocks

### 2.2 Integration Tests

- [ ] **[REQUIRED]** All integration tests pass: `pytest tests/integration/ -v`
- [ ] **[REQUIRED]** Database migrations apply cleanly on fresh database
- [ ] **[REQUIRED]** Database rollback works correctly
- [ ] **[REQUIRED]** Redis session state integration tested
- [ ] **[REQUIRED]** WebSocket connection lifecycle integration tested
- [ ] **[REQUIRED]** JWT authentication integration tested (create + verify + revoke)
- [ ] **[REQUIRED]** Rate limiting integration tested (hit limit, get 429, wait, retry)
- [ ] **[REQUIRED]** Resume parsing integration tested (PDF, DOCX, TXT)
- [ ] **[REQUIRED]** LLM provider fallback integration tested

### 2.3 Performance Tests

- [ ] **[REQUIRED]** `python scripts/check_performance_budget.py` — all budgets consistent
- [ ] **[REQUIRED]** `pytest tests/performance/ --budget-enforcement` — all pass
- [ ] **[REQUIRED]** STT latency p95 <500ms (tested with representative audio samples)
- [ ] **[REQUIRED]** LLM latency p95 <1500ms (tested against actual Gemini API)
- [ ] **[REQUIRED]** TTS latency p95 <800ms (tested against actual Edge TTS)
- [ ] **[REQUIRED]** End-to-end turn latency p95 <4000ms (full pipeline)
- [ ] **[REQUIRED]** API response time p95 <200ms (non-voice endpoints)
- [ ] **[REQUIRED]** Database query time p95 <50ms (common queries)

### 2.4 Load Tests

- [ ] **[REQUIRED]** Platform handles 100 concurrent sessions without errors
- [ ] **[REQUIRED]** Platform handles 500 concurrent sessions with <5% latency degradation
- [ ] **[REQUIRED]** API error rate <0.1% under normal load
- [ ] **[REQUIRED]** WebSocket connection drop rate <0.01% under normal load
- [ ] **[RECOMMENDED]** Load test at 1000 concurrent sessions (for 6-month target)

### 2.5 End-to-End Tests

- [ ] **[REQUIRED]** Full interview flow tested end-to-end (technical, behavioral, HR)
- [ ] **[REQUIRED]** Resume-based interview flow tested end-to-end
- [ ] **[REQUIRED]** Job description-based interview flow tested end-to-end
- [ ] **[REQUIRED]** Session pause/resume tested
- [ ] **[REQUIRED]** Session termination and report generation tested
- [ ] **[REQUIRED]** User registration → login → interview → report flow tested

---

## Section 3: Security

### 3.1 Authentication & Authorization

- [ ] **[REQUIRED]** JWT uses RS256 (verify with `jose.jwt.decode` — algorithm="RS256")
- [ ] **[REQUIRED]** Access token TTL = 15 minutes
- [ ] **[REQUIRED]** Refresh token TTL = 7 days, stored in HttpOnly cookie
- [ ] **[REQUIRED]** Token revocation works (blacklist in Redis)
- [ ] **[REQUIRED]** All API endpoints require authentication (except: `/v1/health*`, `/v1/auth/login`, `/v1/auth/register`, `/v1/auth/refresh`, `/docs`, `/redoc`)
- [ ] **[REQUIRED]** Users can only access their own sessions (resource-level authorization)
- [ ] **[REQUIRED]** Admin-only endpoints protected with `role=admin` check
- [ ] **[REQUIRED]** WebSocket authentication validated on connection (not just token presence)

### 3.2 Input Validation & Injection Prevention

- [ ] **[REQUIRED]** All request bodies validated with Pydantic models
- [ ] **[REQUIRED]** No string-formatted SQL queries anywhere in codebase (`grep -r "f\"SELECT\|f\"INSERT\|f\"UPDATE\|f\"DELETE"` — zero results)
- [ ] **[REQUIRED]** All Redis keys sanitized (alphanumeric + `:.-_` only)
- [ ] **[REQUIRED]** File upload validation (MIME type, size limit, extension check)
- [ ] **[REQUIRED]** Audio upload validation (format, duration, size)
- [ ] **[REQUIRED]** Resume upload size limit enforced (50MB max)

### 3.3 Transport Security

- [ ] **[REQUIRED]** HTTPS enforced (HTTP redirects to HTTPS)
- [ ] **[REQUIRED]** TLS 1.3 minimum (TLS 1.0 and 1.1 disabled)
- [ ] **[REQUIRED]** WebSocket uses `wss://` (not `ws://`) in production
- [ ] **[REQUIRED]** HSTS header set: `Strict-Transport-Security: max-age=31536000; includeSubDomains`

### 3.4 Security Headers

- [ ] **[REQUIRED]** `Content-Security-Policy` header configured
- [ ] **[REQUIRED]** `X-Content-Type-Options: nosniff`
- [ ] **[REQUIRED]** `X-Frame-Options: DENY`
- [ ] **[REQUIRED]** `Referrer-Policy: strict-origin-when-cross-origin`
- [ ] **[REQUIRED]** No `Server` header exposing server version
- [ ] **[REQUIRED]** No `X-Powered-By` header

### 3.5 Secrets & Credentials

- [ ] **[REQUIRED]** Zero secrets in source code (`git grep -i "api_key\|password\|secret\|token" -- "*.py"` reviewed)
- [ ] **[REQUIRED]** `.env` file in `.gitignore`
- [ ] **[REQUIRED]** All production secrets stored in AWS Secrets Manager
- [ ] **[REQUIRED]** JWT private key stored in Secrets Manager (not in codebase)
- [ ] **[REQUIRED]** Gemini API key stored in Secrets Manager
- [ ] **[REQUIRED]** Database password stored in Secrets Manager
- [ ] **[RECOMMENDED]** Secret rotation configured (90-day cycle)

### 3.6 Rate Limiting

- [ ] **[REQUIRED]** Rate limiting enabled on all endpoints
- [ ] **[REQUIRED]** Anonymous users: 20 req/min
- [ ] **[REQUIRED]** Authenticated users: 100 req/min
- [ ] **[REQUIRED]** Rate limit headers present in responses (`X-RateLimit-*`)
- [ ] **[REQUIRED]** 429 response includes `Retry-After` header
- [ ] **[REQUIRED]** Login endpoint has stricter rate limit (5 attempts/5 min per IP)

### 3.7 Security Testing

- [ ] **[REQUIRED]** OWASP Top 10 manually tested (or automated scanner run)
- [ ] **[RECOMMENDED]** Penetration testing by external firm (before public launch)
- [ ] **[RECOMMENDED]** Bug bounty program configured (HackerOne/Bugcrowd)

---

## Section 4: Observability

### 4.1 Metrics

- [ ] **[REQUIRED]** Prometheus metrics endpoint accessible: `GET /metrics`
- [ ] **[REQUIRED]** HTTP request metrics operational (rate, latency, errors)
- [ ] **[REQUIRED]** WebSocket metrics operational (connections, messages, latency)
- [ ] **[REQUIRED]** Voice pipeline metrics operational (STT, LLM, TTS latency)
- [ ] **[REQUIRED]** Database metrics operational (query time, connection pool)
- [ ] **[REQUIRED]** Cache metrics operational (hit rate, eviction rate)
- [ ] **[REQUIRED]** Business metrics operational (sessions, turns, evaluations)
- [ ] **[REQUIRED]** Circuit breaker metrics operational (state, failure count)

### 4.2 Distributed Tracing

- [ ] **[REQUIRED]** OpenTelemetry SDK installed and configured
- [ ] **[REQUIRED]** Traces visible in Jaeger/Grafana Tempo/AWS X-Ray
- [ ] **[REQUIRED]** Correlation IDs present in all log entries
- [ ] **[REQUIRED]** Trace IDs present in log entries (for log-trace correlation)
- [ ] **[REQUIRED]** Critical path spans instrumented: HTTP request → STT → LLM → TTS → response

### 4.3 Logging

- [ ] **[REQUIRED]** All logs are JSON-structured (no plain text logs in production)
- [ ] **[REQUIRED]** Logs shipped to aggregation service (CloudWatch/Loki)
- [ ] **[REQUIRED]** Log retention configured: 90 days production
- [ ] **[REQUIRED]** No passwords, tokens, or PII in logs (`grep -r "password\|token\|email" logs/` reviewed)
- [ ] **[REQUIRED]** Authentication events logged (login, logout, failures)
- [ ] **[REQUIRED]** Authorization failures logged
- [ ] **[REQUIRED]** All exceptions logged with stack traces

### 4.4 Health Checks

- [ ] **[REQUIRED]** `GET /v1/health` returns 200 within 100ms
- [ ] **[REQUIRED]** `GET /v1/health/liveness` used by Kubernetes/ECS liveness probe
- [ ] **[REQUIRED]** `GET /v1/health/readiness` used by Kubernetes/ECS readiness probe
- [ ] **[REQUIRED]** Readiness probe checks: database connectivity, Redis connectivity, LLM provider reachability
- [ ] **[REQUIRED]** Service removed from load balancer when readiness probe fails

### 4.5 Alerting

- [ ] **[REQUIRED]** PagerDuty (or equivalent) configured for critical alerts
- [ ] **[REQUIRED]** Alert: API error rate >1% for 5 minutes → Critical
- [ ] **[REQUIRED]** Alert: API p95 latency >2s for 10 minutes → Warning
- [ ] **[REQUIRED]** Alert: All LLM providers down → Critical
- [ ] **[REQUIRED]** Alert: Database CPU >80% for 10 minutes → Warning
- [ ] **[REQUIRED]** Alert: Redis memory >90% → Warning
- [ ] **[REQUIRED]** Alert: Failed login spike >50/min → Warning
- [ ] **[REQUIRED]** Alert: Deployment failure → Critical
- [ ] **[RECOMMENDED]** Grafana dashboards for all 52 defined metrics
- [ ] **[RECOMMENDED]** On-call rotation configured

---

## Section 5: Database

### 5.1 Schema & Migrations

- [ ] **[REQUIRED]** All migrations in `alembic/versions/` are reviewed and tested
- [ ] **[REQUIRED]** `alembic upgrade head` runs cleanly on fresh database
- [ ] **[REQUIRED]** `alembic downgrade -1` works for all migrations (rollback capability)
- [ ] **[REQUIRED]** No `DROP COLUMN` or `DROP TABLE` in migrations without data backup step
- [ ] **[REQUIRED]** All foreign keys have proper indexes
- [ ] **[REQUIRED]** All commonly queried columns have indexes (`sessions.user_id`, `sessions.status`, `turns.session_id`, etc.)
- [ ] **[REQUIRED]** No N+1 query patterns in API handlers
- [ ] **[RECOMMENDED]** Query execution plans reviewed for slow queries (`EXPLAIN ANALYZE`)

### 5.2 Data Integrity

- [ ] **[REQUIRED]** All NOT NULL constraints enforced at DB level
- [ ] **[REQUIRED]** All UNIQUE constraints enforced at DB level
- [ ] **[REQUIRED]** All ENUM types defined at DB level (not just app level)
- [ ] **[REQUIRED]** Cascade delete behavior verified (deleting user deletes their sessions)
- [ ] **[REQUIRED]** Soft delete implemented for sessions (no hard deletes during interview)

### 5.3 Backups & Recovery

- [ ] **[REQUIRED]** Automated daily backups configured (RDS: 7-day retention)
- [ ] **[REQUIRED]** Backup restore tested (restore to point-in-time works)
- [ ] **[REQUIRED]** Multi-AZ enabled for production RDS
- [ ] **[REQUIRED]** Read replica configured for analytics/reports
- [ ] **[RECOMMENDED]** Cross-region snapshot replication for disaster recovery

### 5.4 Performance

- [ ] **[REQUIRED]** Connection pooling configured (PgBouncer or SQLAlchemy pool)
- [ ] **[REQUIRED]** Connection pool size appropriate for workload (default: 25)
- [ ] **[REQUIRED]** `pg_stat_activity` reviewed — no long-running queries (>30s)
- [ ] **[REQUIRED]** `pg_stat_user_indexes` reviewed — no unused indexes
- [ ] **[RECOMMENDED]** `autovacuum` settings tuned for write-heavy tables (sessions, turns)

---

## Section 6: Infrastructure & Deployment

### 6.1 Container

- [ ] **[REQUIRED]** Docker image built from non-root user
- [ ] **[REQUIRED]** Docker image size <500MB
- [ ] **[REQUIRED]** No secrets in Docker image layers (`docker history --no-trunc` reviewed)
- [ ] **[REQUIRED]** Container starts in <30 seconds
- [ ] **[REQUIRED]** Container handles SIGTERM gracefully (in-flight requests complete)
- [ ] **[REQUIRED]** Graceful shutdown timeout ≥30 seconds (allows requests to drain)

### 6.2 Auto-Scaling

- [ ] **[REQUIRED]** ECS auto-scaling policies configured (CPU, memory, request count)
- [ ] **[REQUIRED]** Minimum 2 containers running at all times (High Availability)
- [ ] **[REQUIRED]** Scale-out trigger tested (CPU >70% triggers new container within 2 minutes)
- [ ] **[REQUIRED]** Scale-in cooldown ≥5 minutes (prevents flapping)

### 6.3 Networking

- [ ] **[REQUIRED]** Backend containers NOT publicly accessible (only ALB is public)
- [ ] **[REQUIRED]** Security groups allow only necessary traffic
- [ ] **[REQUIRED]** RDS accessible only from application security group
- [ ] **[REQUIRED]** Redis accessible only from application security group
- [ ] **[REQUIRED]** VPC flow logs enabled for security auditing
- [ ] **[RECOMMENDED]** Private subnets used for all backend resources

### 6.4 SSL/TLS Certificates

- [ ] **[REQUIRED]** SSL certificate from trusted CA (AWS ACM or Let's Encrypt)
- [ ] **[REQUIRED]** Certificate auto-renewal configured (ACM: automatic; Let's Encrypt: certbot)
- [ ] **[REQUIRED]** Certificate expiry alert configured (>30 days warning, >7 days critical)

### 6.5 DNS

- [ ] **[REQUIRED]** `api.interview-platform.com` resolves to ALB
- [ ] **[REQUIRED]** Route 53 health check configured for failover
- [ ] **[REQUIRED]** TTL set appropriately (60s for active load balancers, 300s for stable IPs)

---

## Section 7: CI/CD Pipeline

### 7.1 Pipeline Gates

- [ ] **[REQUIRED]** Merging to `main` requires 2 approvals
- [ ] **[REQUIRED]** All status checks must pass before merge (lint, tests, build)
- [ ] **[REQUIRED]** Direct push to `main` blocked
- [ ] **[REQUIRED]** Production deployment requires manual approval (2 approvers)
- [ ] **[REQUIRED]** Deployment logs retained for 90 days

### 7.2 Blue-Green Deployment

- [ ] **[REQUIRED]** Blue environment running before green is deployed
- [ ] **[REQUIRED]** Green environment health check passes before traffic switch
- [ ] **[REQUIRED]** Traffic switch is instant (no downtime)
- [ ] **[REQUIRED]** Automatic rollback if post-deployment health check fails
- [ ] **[REQUIRED]** Rollback takes <5 minutes

### 7.3 Rollback Procedure

- [ ] **[REQUIRED]** Rollback procedure documented in runbook
- [ ] **[REQUIRED]** Rollback tested (at least once before production)
- [ ] **[REQUIRED]** Database rollback procedure documented (Alembic downgrade)
- [ ] **[REQUIRED]** Rollback does NOT require code changes

---

## Section 8: Compliance & Privacy

### 8.1 GDPR

- [ ] **[REQUIRED]** Privacy policy written and accessible
- [ ] **[REQUIRED]** Terms of service written and accessible
- [ ] **[REQUIRED]** User consent collected during registration
- [ ] **[REQUIRED]** Data export endpoint working: `GET /v1/users/me/export`
- [ ] **[REQUIRED]** Account deletion endpoint working: `DELETE /v1/users/me`
- [ ] **[REQUIRED]** Data deletion actually removes PII (not just marks as deleted)
- [ ] **[REQUIRED]** Data retention policy enforced (session audio deleted after 90 days)
- [ ] **[RECOMMENDED]** Data Processing Agreement (DPA) template created

### 8.2 Data Minimization

- [ ] **[REQUIRED]** Only necessary user data collected (name, email, no tracking)
- [ ] **[REQUIRED]** Audio data deleted after processing (not stored unless user consents)
- [ ] **[REQUIRED]** Resume content encrypted at rest
- [ ] **[RECOMMENDED]** Data flow diagram created for compliance team

---

## Section 9: Operational Readiness

### 9.1 Runbooks

- [ ] **[REQUIRED]** Runbook: High API error rate (diagnosis steps + mitigation)
- [ ] **[REQUIRED]** Runbook: LLM provider outage (how to switch provider)
- [ ] **[REQUIRED]** Runbook: Database failover (automatic + manual steps)
- [ ] **[REQUIRED]** Runbook: Redis failure (impact + mitigation)
- [ ] **[REQUIRED]** Runbook: Deployment rollback (step-by-step)
- [ ] **[REQUIRED]** Runbook: Security incident response (5-phase playbook)
- [ ] **[RECOMMENDED]** Runbook: High latency investigation

### 9.2 On-Call

- [ ] **[REQUIRED]** On-call rotation configured in PagerDuty
- [ ] **[REQUIRED]** Escalation policy defined (L1 → L2 → Management)
- [ ] **[REQUIRED]** Critical alerts page on-call engineer within 5 minutes
- [ ] **[REQUIRED]** On-call engineer has access to all production systems
- [ ] **[RECOMMENDED]** On-call rotation includes at least 3 engineers

### 9.3 Capacity Planning

- [ ] **[REQUIRED]** Current capacity documented (max concurrent sessions, requests/sec)
- [ ] **[REQUIRED]** Traffic forecast for next 3 months documented
- [ ] **[REQUIRED]** Scaling plan ready if traffic exceeds 2x forecast
- [ ] **[RECOMMENDED]** Cost forecast for next 3 months (based on scaling plan)

---

## Section 10: Final Sign-Off

### Pre-Launch Gate

| Check | Owner | Status | Date |
|-------|-------|--------|------|
| **Architecture Review** | Lead Architect | ☐ Pending | |
| **Security Review** | Security Lead | ☐ Pending | |
| **Performance Sign-Off** | Performance Lead | ☐ Pending | |
| **Infrastructure Sign-Off** | DevOps Lead | ☐ Pending | |
| **QA Sign-Off** | QA Lead | ☐ Pending | |
| **Product Sign-Off** | Product Manager | ☐ Pending | |

### Launch Decision

- [ ] All REQUIRED items checked
- [ ] All REQUIRED sign-offs obtained
- [ ] Rollback procedure rehearsed
- [ ] On-call team briefed on launch
- [ ] Monitoring dashboards open during launch
- [ ] War room / Slack channel created for launch day

---

## Quick Reference: Run All Checks

```bash
#!/bin/bash
# scripts/run_production_checks.sh

echo "=== Running Production Readiness Checks ==="

echo ""
echo "--- 1. Architecture Validation ---"
python scripts/validate_architecture.py

echo ""
echo "--- 2. Performance Budget Validation ---"
python scripts/check_performance_budget.py

echo ""
echo "--- 3. Linting ---"
ruff check app/ tests/
black --check app/ tests/
mypy app/

echo ""
echo "--- 4. Security Scanning ---"
safety check
bandit -r app/ -f text

echo ""
echo "--- 5. Unit Tests ---"
pytest tests/unit/ --cov=app --cov-fail-under=80 -v

echo ""
echo "--- 6. Integration Tests ---"
pytest tests/integration/ -v

echo ""
echo "--- 7. Performance Tests ---"
pytest tests/performance/ --budget-enforcement -v

echo ""
echo "=== All checks complete. Review output above. ==="
```

Run as: `bash scripts/run_production_checks.sh`

---

*This checklist is a living document. Update it as the platform evolves. Never skip REQUIRED items.*
