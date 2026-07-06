# Database Architecture

## Overview

The AI Interview Platform uses **PostgreSQL 15+** as the primary relational database with **SQLAlchemy 2.0** async ORM for data access. The architecture follows **Clean Architecture** principles with a clear separation between domain models and database models.

## Technology Stack

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|---------|
| Database | PostgreSQL | 15+ | Primary data store |
| ORM | SQLAlchemy | 2.0+ | Async database access |
| Driver | asyncpg | 0.29+ | Async PostgreSQL driver |
| Migrations | Alembic | 1.13+ | Schema version control |
| Connection Pool | SQLAlchemy Pool | 2.0+ | Connection management |

## Architecture Layers

```
┌─────────────────────────────────────────────────────────┐
│                   Application Layer                      │
│              (Services, Use Cases)                       │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│              Repository Pattern Layer                    │
│    (BaseRepository, UnitOfWork, Repository Interfaces)   │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│                  ORM Models Layer                        │
│         (SQLAlchemy Models, Relationships)               │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│              Database Infrastructure                     │
│    (Engine, Session Factory, Connection Pool)           │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│                   PostgreSQL 15+                         │
└─────────────────────────────────────────────────────────┘
```

## Database Schema

### Entity Relationship Diagram

```
┌──────────────┐         ┌─────────────────┐
│    Users     │────┬────│    Resumes      │
│              │    │    │                 │
│  - id (PK)   │    │    │  - id (PK)      │
│  - email     │    │    │  - user_id (FK) │
│  - password  │    │    │  - file_path    │
│  - role      │    │    │  - parsed_data  │
└──────┬───────┘    │    └────────┬────────┘
       │            │             │
       │            │             │
       │      ┌─────▼─────────────▼────┐
       │      │  InterviewSessions     │
       │      │                        │
       └──────│  - id (PK)             │
              │  - user_id (FK)        │
              │  - resume_id (FK)      │
              │  - job_desc_id (FK)    │
              │  - type                │
              │  - status              │
              │  - started_at          │
              │  - ended_at            │
              └────┬──────────┬────────┘
                   │          │
         ┌─────────┘          └─────────┐
         │                              │
    ┌────▼─────┐                  ┌─────▼──────┐
    │Questions │                  │  Answers   │
    │          │                  │            │
    │- id (PK) │◄─────────────────│- id (PK)   │
    │- session │                  │- question  │
    │- text    │                  │- session   │
    │- type    │                  │- text      │
    └──────────┘                  │- audio_url │
                                  └─────┬──────┘
                                        │
                          ┌─────────────┴────────────┐
                          │                          │
                    ┌─────▼──────┐          ┌────────▼─────┐
                    │   Scores   │          │    Reports   │
                    │            │          │              │
                    │ - id (PK)  │          │ - id (PK)    │
                    │ - answer   │          │ - session    │
                    │ - category │          │ - overall    │
                    │ - score    │          │ - strengths  │
                    └────────────┘          │ - improve    │
                                           └──────────────┘
```

### Core Tables

#### 1. **users** - User Accounts

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) NOT NULL,  -- ENUM: candidate, admin
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,
    last_login_at TIMESTAMP WITH TIME ZONE,
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_users_email ON users(email) WHERE NOT is_deleted;
CREATE INDEX idx_users_role ON users(role) WHERE NOT is_deleted;
```

**Purpose**: Store user authentication and profile information.

**Key Features**:
- UUID primary key for distributed systems
- Email uniqueness constraint
- Soft delete support
- Role-based access control (RBAC)
- Audit trail (created_by, updated_by)

---

#### 2. **resumes** - User Resume Documents

```sql
CREATE TABLE resumes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_path VARCHAR(500) NOT NULL,
    original_filename VARCHAR(255),
    file_size_bytes INTEGER,
    mime_type VARCHAR(100),
    parsed_content JSONB,
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_resumes_user ON resumes(user_id) WHERE NOT is_deleted;
CREATE INDEX idx_resumes_parsed_content ON resumes USING gin(parsed_content);
```

**Purpose**: Store uploaded resume files and parsed content.

**Key Features**:
- JSONB for flexible resume structure
- GIN index for fast JSONB queries
- File metadata tracking
- One-to-many with users

---

#### 3. **job_descriptions** - Job Postings

```sql
CREATE TABLE job_descriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    company_name VARCHAR(255),
    description TEXT NOT NULL,
    requirements TEXT,
    parsed_content JSONB,
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_job_desc_user ON job_descriptions(user_id) WHERE NOT is_deleted;
CREATE INDEX idx_job_desc_parsed ON job_descriptions USING gin(parsed_content);
```

**Purpose**: Store job descriptions for targeted interview preparation.

---

#### 4. **interview_sessions** - Interview Sessions

```sql
CREATE TABLE interview_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    resume_id UUID REFERENCES resumes(id) ON DELETE SET NULL,
    job_description_id UUID REFERENCES job_descriptions(id) ON DELETE SET NULL,
    
    interview_type VARCHAR(50) NOT NULL,  -- technical, hr, behavioral
    status VARCHAR(50) NOT NULL,  -- pending, in_progress, completed, failed
    
    started_at TIMESTAMP WITH TIME ZONE,
    ended_at TIMESTAMP WITH TIME ZONE,
    duration_seconds INTEGER,
    
    context JSONB,  -- Interview context and metadata
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_sessions_user ON interview_sessions(user_id) WHERE NOT is_deleted;
CREATE INDEX idx_sessions_status ON interview_sessions(status) WHERE NOT is_deleted;
CREATE INDEX idx_sessions_type ON interview_sessions(interview_type) WHERE NOT is_deleted;
CREATE INDEX idx_sessions_created ON interview_sessions(created_at DESC) WHERE NOT is_deleted;
```

**Purpose**: Track individual interview sessions with status and timing.

**Key Features**:
- Session lifecycle tracking (pending → in_progress → completed)
- Duration calculation
- Context storage for interview state
- Relationships to resume and job description

---

#### 5. **questions** - Interview Questions

```sql
CREATE TABLE questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    
    question_text TEXT NOT NULL,
    question_type VARCHAR(50) NOT NULL,  -- technical, behavioral, situational
    difficulty_level VARCHAR(20),  -- easy, medium, hard
    
    sequence_number INTEGER NOT NULL,
    asked_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    context JSONB,  -- Question metadata
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_questions_session ON questions(session_id, sequence_number) WHERE NOT is_deleted;
CREATE INDEX idx_questions_type ON questions(question_type) WHERE NOT is_deleted;
```

**Purpose**: Store interview questions asked during sessions.

---

#### 6. **answers** - User Answers

```sql
CREATE TABLE answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    
    answer_text TEXT NOT NULL,
    audio_url VARCHAR(500),
    transcription_confidence FLOAT,
    
    answered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    duration_seconds INTEGER,
    
    metadata JSONB,  -- Additional answer metadata
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_answers_session ON answers(session_id) WHERE NOT is_deleted;
CREATE INDEX idx_answers_question ON answers(question_id) WHERE NOT is_deleted;
CREATE INDEX idx_answers_answered ON answers(answered_at DESC) WHERE NOT is_deleted;
```

**Purpose**: Store user answers with audio and transcription.

---

#### 7. **scores** - Answer Scores

```sql
CREATE TABLE scores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    answer_id UUID NOT NULL REFERENCES answers(id) ON DELETE CASCADE,
    
    category VARCHAR(100) NOT NULL,  -- technical_accuracy, communication, etc.
    score_value FLOAT NOT NULL CHECK (score_value BETWEEN 0 AND 100),
    max_score FLOAT DEFAULT 100,
    
    feedback TEXT,
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_scores_answer ON scores(answer_id) WHERE NOT is_deleted;
CREATE INDEX idx_scores_category ON scores(category) WHERE NOT is_deleted;
```

**Purpose**: Store individual scoring metrics for answers.

---

#### 8. **evaluation_records** - AI Evaluation History

```sql
CREATE TABLE evaluation_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    answer_id UUID NOT NULL REFERENCES answers(id) ON DELETE CASCADE,
    
    evaluator_type VARCHAR(50) NOT NULL,  -- ai_model_name
    evaluation_result JSONB NOT NULL,
    
    processing_time_ms INTEGER,
    model_version VARCHAR(50),
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_eval_answer ON evaluation_records(answer_id) WHERE NOT is_deleted;
CREATE INDEX idx_eval_type ON evaluation_records(evaluator_type) WHERE NOT is_deleted;
CREATE INDEX idx_eval_result ON evaluation_records USING gin(evaluation_result);
```

**Purpose**: Audit trail of AI evaluations for transparency.

---

#### 9. **reports** - Interview Reports

```sql
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    
    overall_score FLOAT NOT NULL CHECK (overall_score BETWEEN 0 AND 100),
    
    strengths TEXT[],
    areas_for_improvement TEXT[],
    detailed_feedback JSONB,
    recommendations JSONB,
    
    generated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT false,
    deleted_at TIMESTAMP WITH TIME ZONE,
    version INTEGER DEFAULT 1,
    created_by UUID,
    updated_by UUID
);

CREATE INDEX idx_reports_session ON reports(session_id) WHERE NOT is_deleted;
CREATE INDEX idx_reports_score ON reports(overall_score DESC) WHERE NOT is_deleted;
CREATE INDEX idx_reports_generated ON reports(generated_at DESC) WHERE NOT is_deleted;
```

**Purpose**: Store comprehensive interview reports with feedback.

---

## ORM Models

### Base Model Architecture

All ORM models inherit from `AuditableModel` which provides:

```python
class AuditableModel(Base):
    """Base model with all audit features."""
    
    __abstract__ = True
    
    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
    
    # Soft Delete
    is_deleted: Mapped[bool] = mapped_column(default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)
    
    # Versioning (Optimistic Locking)
    version: Mapped[int] = mapped_column(default=1)
    
    # Audit Trail
    created_by: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
```

### Key Features

1. **UUID Primary Keys**: Globally unique, distributed-system friendly
2. **Timestamps**: Automatic `created_at` and `updated_at` tracking
3. **Soft Delete**: Logical deletion with `is_deleted` flag
4. **Optimistic Locking**: Version field for concurrent update detection
5. **Audit Trail**: Track who created/updated records

---

## Repository Pattern

### Architecture

```
┌─────────────────────────────────────────────────────┐
│           Application / Service Layer               │
└──────────────────┬──────────────────────────────────┘
                   │
                   │ depends on
                   ▼
┌─────────────────────────────────────────────────────┐
│         Repository Interfaces (Protocols)            │
│  IUserRepository, IResumeRepository, etc.           │
└──────────────────┬──────────────────────────────────┘
                   │
                   │ implemented by
                   ▼
┌─────────────────────────────────────────────────────┐
│        BaseRepository[T] (Generic CRUD)             │
│  + create, get_by_id, update, delete               │
│  + list_all, paginate, count                       │
│  + soft_delete, hard_delete                        │
└──────────────────┬──────────────────────────────────┘
                   │
                   │ uses
                   ▼
┌─────────────────────────────────────────────────────┐
│            SQLAlchemy AsyncSession                   │
└─────────────────────────────────────────────────────┘
```

### BaseRepository

Provides generic CRUD operations for all entities:

```python
class BaseRepository(Generic[T]):
    """
    Generic async repository with:
    - CRUD operations
    - Soft delete support
    - Pagination
    - Filtering (excludes soft-deleted by default)
    """
    
    async def create(self, entity: T) -> T
    async def get_by_id(self, entity_id: UUID, include_deleted: bool = False) -> T | None
    async def update(self, entity: T) -> T
    async def soft_delete(self, entity_id: UUID) -> bool
    async def hard_delete(self, entity_id: UUID) -> bool
    async def list_all(self, include_deleted: bool = False) -> list[T]
    async def paginate(self, page: int, page_size: int) -> PaginatedResult[T]
    async def count(self, include_deleted: bool = False) -> int
```

### Unit of Work Pattern

Manages transaction boundaries and ensures atomicity:

```python
async with UnitOfWork(session_factory) as uow:
    # Multiple operations in single transaction
    user = await user_repo.create(user)
    resume = await resume_repo.create(resume)
    session = await session_repo.create(interview_session)
    
    # Commit all or rollback all
    await uow.commit()
```

**Benefits**:
- Atomic transactions across multiple repositories
- Automatic rollback on exceptions
- Explicit commit/rollback control
- Session lifecycle management

---

## Database Infrastructure

### Connection Management

#### Engine Configuration

```python
engine = create_async_engine(
    database_url,
    echo=debug,
    pool_size=10,                # Connection pool size
    max_overflow=20,             # Max extra connections
    pool_pre_ping=True,          # Test connections before use
    pool_recycle=3600,           # Recycle connections every hour
    connect_args={
        "server_settings": {
            "jit": "off",        # Disable JIT for compatibility
            "application_name": "ai-interview-backend"
        }
    }
)
```

#### Session Factory

```python
async_session_maker = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,      # Keep objects usable after commit
    autoflush=False,             # Manual flush control
    autocommit=False,            # Explicit transaction control
)
```

### FastAPI Dependency Injection

```python
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database sessions."""
    async with async_session_maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

Usage in routes:

```python
@router.get("/users/{user_id}")
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    repo = BaseRepository(db, UserModel)
    user = await repo.get_by_id(user_id)
    return user
```

---

## Migrations (Alembic)

### Directory Structure

```
alembic/
├── versions/
│   ├── 0001_initial_schema.py
│   ├── 0002_add_feature_x.py
│   └── ...
├── env.py              # Migration environment
└── script.py.mako      # Migration template
```

### Common Operations

#### Create Migration

```bash
# Auto-generate from model changes
alembic revision --autogenerate -m "Add feature X"

# Empty migration for data operations
alembic revision -m "Seed initial data"
```

#### Apply Migrations

```bash
# Upgrade to latest
alembic upgrade head

# Upgrade to specific version
alembic upgrade 0002

# Downgrade one version
alembic downgrade -1

# Show current version
alembic current

# Show migration history
alembic history
```

### Migration Best Practices

1. **Always review auto-generated migrations** - Check for accuracy
2. **Test migrations on copy of production data** - Verify safety
3. **Write both upgrade and downgrade** - Enable rollback
4. **Keep migrations small and focused** - Easier to debug
5. **Never modify applied migrations** - Create new migration instead

---

## Performance Optimization

### Indexing Strategy

#### 1. **Primary Keys** (Automatic)
- All tables have UUID primary key with B-tree index

#### 2. **Foreign Keys**
- Indexed for efficient JOIN operations
- Example: `idx_resumes_user`, `idx_sessions_user`

#### 3. **Query Filters**
- Common WHERE clauses indexed
- Example: `idx_users_email`, `idx_sessions_status`

#### 4. **Soft Delete**
- Partial indexes excluding deleted records
- Example: `WHERE NOT is_deleted`

#### 5. **JSONB Columns**
- GIN indexes for JSON queries
- Example: `idx_resumes_parsed_content`

#### 6. **Timestamp Ranges**
- Indexes on `created_at`, `updated_at` for date filtering

### Query Optimization

#### 1. **Eager Loading**

Avoid N+1 queries with `selectinload`:

```python
# BAD: N+1 queries
sessions = await session.execute(select(InterviewSessionModel))
for sess in sessions:
    print(sess.questions)  # Lazy load - 1 query per session

# GOOD: Single query with JOIN
sessions = await session.execute(
    select(InterviewSessionModel)
    .options(selectinload(InterviewSessionModel.questions))
)
```

#### 2. **Pagination**

Always paginate large result sets:

```python
result = await repo.paginate(page=1, page_size=20)
# Returns: PaginatedResult with items, total, has_next, etc.
```

#### 3. **Selective Columns**

Fetch only needed columns:

```python
# Instead of fetching entire model
result = await session.execute(
    select(UserModel.id, UserModel.email, UserModel.full_name)
)
```

#### 4. **Batch Operations**

Use bulk operations for multiple inserts:

```python
questions = [Question(...) for _ in range(100)]
session.add_all(questions)
await session.commit()  # Single transaction
```

### Connection Pooling

- **Pool Size**: 10 connections (adjust based on load)
- **Max Overflow**: 20 extra connections during spikes
- **Pool Pre-Ping**: Test connections before use (prevent stale connections)
- **Pool Recycle**: Recycle connections every hour (prevent timeout)

---

## Testing Strategy

### Test Database Setup

```python
# Use separate test database
DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_test"

# In-memory SQLite for fast unit tests
UNIT_TEST_URL = "sqlite+aiosqlite:///:memory:"
```

### Test Fixtures

#### 1. **Session-Scoped Engine**
- Created once per test session
- Creates all tables at start
- Drops all tables at end

#### 2. **Function-Scoped Session**
- New session per test
- Uses SAVEPOINT for transaction rollback
- Ensures test isolation

#### 3. **Test Data Factories**
- Use Faker for realistic test data
- Factory functions for common entities

### Running Tests

```bash
# All tests
pytest

# Unit tests only (fast)
pytest tests/unit

# Integration tests (requires PostgreSQL)
pytest tests/integration

# Parallel execution
pytest -n auto

# With coverage
pytest --cov=app --cov-report=html
```

---

## Security Best Practices

### 1. **SQL Injection Prevention**

✅ **Always use parameterized queries:**

```python
# GOOD: Parameterized
result = await session.execute(
    select(UserModel).where(UserModel.email == email)
)

# BAD: String interpolation (vulnerable)
query = f"SELECT * FROM users WHERE email = '{email}'"
```

### 2. **Sensitive Data**

- **Never log** SQL queries with sensitive data in production
- **Encrypt** sensitive fields (e.g., SSN, credit cards) at application level
- **Hash passwords** with bcrypt (never store plain text)

### 3. **Connection Security**

- Use **SSL/TLS** for database connections in production
- **Restrict database access** by IP/VPC
- **Use separate credentials** for each environment

### 4. **Access Control**

- **Least privilege** - Grant only required permissions
- **Read-only users** for reporting/analytics
- **Separate service accounts** per application

### 5. **Audit Trail**

- Track **who** (created_by, updated_by)
- Track **when** (created_at, updated_at)
- Track **what** (version for optimistic locking)

---

## Monitoring & Maintenance

### Health Checks

```python
@router.get("/health/database")
async def database_health():
    """Check database connectivity."""
    try:
        await ping_db()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

### Metrics to Monitor

1. **Connection Pool**
   - Pool size utilization
   - Overflow connections
   - Connection wait time

2. **Query Performance**
   - Slow query log (> 1 second)
   - Query execution count
   - Average query time

3. **Database Size**
   - Table sizes
   - Index sizes
   - Growth rate

4. **Locks & Deadlocks**
   - Lock wait time
   - Deadlock frequency

### Maintenance Tasks

#### 1. **Vacuum & Analyze** (PostgreSQL)

```sql
-- Regular vacuum (automated)
VACUUM ANALYZE;

-- Full vacuum (downtime required)
VACUUM FULL;
```

#### 2. **Index Maintenance**

```sql
-- Rebuild indexes
REINDEX TABLE users;

-- Check for unused indexes
SELECT * FROM pg_stat_user_indexes WHERE idx_scan = 0;
```

#### 3. **Backup Strategy**

- **Daily automated backups** with retention policy
- **Point-in-time recovery** enabled
- **Test restore process** regularly
- **Offsite backup storage**

---

## Troubleshooting

### Common Issues

#### 1. **Connection Pool Exhausted**

**Symptom**: `TimeoutError: QueuePool limit of size 10 overflow 20 reached`

**Solution**:
- Increase pool size: `pool_size=20`
- Increase max overflow: `max_overflow=40`
- Check for connection leaks (unclosed sessions)

#### 2. **Slow Queries**

**Symptom**: Requests taking > 1 second

**Solution**:
- Enable SQL logging: `echo=True`
- Use `EXPLAIN ANALYZE` to check query plan
- Add missing indexes
- Optimize JOIN operations

#### 3. **Deadlocks**

**Symptom**: `DeadlockDetected` exception

**Solution**:
- Always acquire locks in same order
- Keep transactions short
- Use `SELECT FOR UPDATE SKIP LOCKED` for job queues

#### 4. **Migration Conflicts**

**Symptom**: `alembic.util.exc.CommandError: Target database is not up to date`

**Solution**:
```bash
# Check current version
alembic current

# Check pending migrations
alembic history

# Apply migrations
alembic upgrade head
```

---

## Future Enhancements

### Planned Improvements

1. **Read Replicas**
   - Separate read/write connections
   - Load balancing for read queries
   - Reduce primary database load

2. **Partitioning**
   - Partition large tables by date (e.g., `interview_sessions`)
   - Improve query performance on historical data
   - Simplify data archival

3. **Caching Layer**
   - Redis cache for frequently accessed data
   - Cache invalidation strategy
   - Reduce database load

4. **Full-Text Search**
   - PostgreSQL full-text search on resume content
   - Search by skills, experience, etc.
   - Alternative: Elasticsearch integration

5. **Time-Series Data**
   - Store interview metrics in time-series DB (TimescaleDB)
   - Efficient analytics queries
   - Long-term trend analysis

---

## References

- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [FastAPI Database Guide](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [Clean Architecture Principles](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
