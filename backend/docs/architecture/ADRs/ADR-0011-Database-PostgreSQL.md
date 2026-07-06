# ADR-0011: PostgreSQL as Primary Database

**Status:** Accepted  
**Date:** 2026-07-05  

## Context

The platform requires persistent storage for users, resumes, interview sessions, questions, answers, scores, evaluations, and reports. The data model is relational with occasional flexible metadata fields (parsed resume JSON, topic weights, emotion signal vectors).

## Decision

Use **PostgreSQL 16** with **SQLAlchemy 2.x async ORM** and **Alembic** migrations.

## Rationale

| Requirement | PostgreSQL | MongoDB | DynamoDB | MySQL |
|---|---|---|---|---|
| ACID transactions | ✅ Full | ⚠️ Limited | ✅ | ✅ |
| JSONB flexible metadata | ✅ Native | ✅ Native | ✅ | ⚠️ JSON |
| Async Python driver | ✅ asyncpg | ✅ Motor | ⚠️ aioboto3 | ⚠️ aiomysql |
| Complex joins (reports) | ✅ Excellent | ❌ No joins | ❌ | ✅ |
| Full-text search | ✅ Native | ✅ | ⚠️ | ⚠️ |
| Managed cloud option | ✅ RDS/CloudSQL | ✅ Atlas | ✅ | ✅ RDS |
| Schema migrations | ✅ Alembic | ⚠️ Manual | ❌ | ✅ Alembic |

**PostgreSQL 16 specific features used:**
- `gen_random_uuid()` — native UUID generation (no application-side UUID)
- `JSONB` — parsed_data columns for resumes and JDs (indexed, queryable)
- `TIMESTAMPTZ` — timezone-aware timestamps throughout
- `ON DELETE CASCADE` — referential integrity on user data deletion
- Partial indexes — `CREATE INDEX ... WHERE status = 'ACTIVE'`

## Schema Design Principles

1. **UUIDs as primary keys**: Non-sequential, safe for distributed generation, no enumeration attacks
2. **Soft references for user data**: `user_id` on every user-owned table; `WHERE user_id = :current_user` in all queries
3. **JSONB for flexible metadata**: `config`, `metadata`, `parsed_data` columns — avoids schema migration for evolving data
4. **Temporal columns**: `created_at`, `updated_at` on every table; `started_at`, `ended_at` on sessions
5. **Partition strategy** (Year 1+): Partition `answers`, `scores`, `evaluation_records` by `created_at` monthly after 1M rows

## Async Configuration

```python
# infrastructure/database/session.py
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,        # default: 10
    max_overflow=settings.DATABASE_MAX_OVERFLOW,   # default: 20
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,   # default: 30s
    echo=settings.DATABASE_ECHO_SQL,
)
```

## Connection Pooling

```
Development:  SQLAlchemy internal pool (pool_size=5)
Production:   PgBouncer in transaction mode
              (100 app connections → 10 actual DB connections)
              Configured via DATABASE_URL pointing to PgBouncer
```

## Read Replica Strategy (Phase 3+)

```
Write path:  application → PRIMARY PostgreSQL
Read path:   history queries, reports, analytics → READ REPLICA
             (configured via separate DATABASE_REPLICA_URL env var)
```

## Consequences

- **Positive**: Full ACID for financial-grade data consistency (scores, reports)
- **Positive**: asyncpg delivers among the fastest async Postgres drivers
- **Positive**: JSONB columns avoid future migrations for metadata evolution
- **Positive**: Alembic migrations are version-controlled and reversible
- **Negative**: Schema changes require Alembic migrations (vs. schema-less MongoDB)
- **Negative**: At very high write volume (>10K writes/s), may need sharding — not expected in this use case
