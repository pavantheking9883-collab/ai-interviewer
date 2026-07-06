# Database Quick Reference

Quick reference for common database operations in the AI Interview Platform.

## Table of Contents

- [Setup & Configuration](#setup--configuration)
- [Common Queries](#common-queries)
- [Repository Usage](#repository-usage)
- [Unit of Work](#unit-of-work)
- [Migrations](#migrations)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)

---

## Setup & Configuration

### Environment Variables

```bash
# .env file
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/ai_interview_dev
ENVIRONMENT=development
DEBUG=true
```

### Initialize Database

```bash
# Run migrations
alembic upgrade head

# Or use Docker Compose
docker-compose up -d db
```

### Verify Connection

```python
from app.infrastructure.database.init_db import ping_db

# Check if database is accessible
try:
    await ping_db()
    print("✓ Database connected")
except Exception as e:
    print(f"✗ Database connection failed: {e}")
```

---

## Common Queries

### Basic CRUD Operations

```python
from app.infrastructure.database.repositories.base import BaseRepository
from app.infrastructure.database.models.user import UserModel, UserRole
from sqlalchemy.ext.asyncio import AsyncSession

# Get session (in FastAPI route)
@router.post("/users")
async def create_user(db: AsyncSession = Depends(get_db)):
    repo = BaseRepository(db, UserModel)
    
    # CREATE
    user = UserModel(
        email="user@example.com",
        hashed_password="hashed_password",
        full_name="John Doe",
        role=UserRole.CANDIDATE,
    )
    created_user = await repo.create(user)
    await db.commit()
    
    # READ
    user = await repo.get_by_id(created_user.id)
    
    # UPDATE
    user.full_name = "Jane Doe"
    updated_user = await repo.update(user)
    await db.commit()
    
    # SOFT DELETE
    await repo.soft_delete(user.id)
    await db.commit()
    
    # HARD DELETE (permanent)
    await repo.hard_delete(user.id)
    await db.commit()
```

### List & Pagination

```python
# List all (excludes soft-deleted)
users = await repo.list_all()

# List all including soft-deleted
all_users = await repo.list_all(include_deleted=True)

# Paginate results
page = await repo.paginate(page=1, page_size=20)
print(f"Total: {page.total}, Page: {page.page}/{page.total_pages}")
for user in page.items:
    print(user.email)

# Count
count = await repo.count()
```

### Custom Queries

```python
from sqlalchemy import select, and_, or_

# Simple filter
stmt = select(UserModel).where(UserModel.role == UserRole.CANDIDATE)
result = await db.execute(stmt)
candidates = result.scalars().all()

# Multiple conditions
stmt = select(UserModel).where(
    and_(
        UserModel.role == UserRole.CANDIDATE,
        UserModel.is_active == True,
        UserModel.is_deleted == False,
    )
)

# OR conditions
stmt = select(UserModel).where(
    or_(
        UserModel.email.like("%@example.com"),
        UserModel.full_name.ilike("%john%"),
    )
)

# Ordering
stmt = select(UserModel).order_by(UserModel.created_at.desc())

# Limit
stmt = select(UserModel).limit(10).offset(20)
```

### Joins & Relationships

```python
from sqlalchemy.orm import selectinload

# Eager load relationships (avoid N+1)
stmt = (
    select(InterviewSessionModel)
    .where(InterviewSessionModel.user_id == user_id)
    .options(
        selectinload(InterviewSessionModel.questions),
        selectinload(InterviewSessionModel.answers),
    )
)
result = await db.execute(stmt)
sessions = result.scalars().all()

# Now questions and answers are loaded
for session in sessions:
    print(f"Session {session.id} has {len(session.questions)} questions")
```

### Aggregations

```python
from sqlalchemy import func, select

# Count by group
stmt = (
    select(
        UserModel.role,
        func.count(UserModel.id).label("count")
    )
    .where(UserModel.is_deleted == False)
    .group_by(UserModel.role)
)
result = await db.execute(stmt)
role_counts = result.all()

# Average score
stmt = select(func.avg(ScoreModel.score_value)).where(
    ScoreModel.answer_id == answer_id
)
result = await db.execute(stmt)
avg_score = result.scalar()
```

---

## Repository Usage

### Create Custom Repository

```python
from app.infrastructure.database.repositories.base import BaseRepository
from app.infrastructure.database.models.user import UserModel

class UserRepository(BaseRepository[UserModel]):
    """Custom user repository with additional methods."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, UserModel)
    
    async def get_by_email(self, email: str) -> UserModel | None:
        """Find user by email."""
        stmt = select(UserModel).where(
            and_(
                UserModel.email == email,
                UserModel.is_deleted == False,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_active_candidates(self) -> list[UserModel]:
        """Get all active candidates."""
        stmt = select(UserModel).where(
            and_(
                UserModel.role == UserRole.CANDIDATE,
                UserModel.is_active == True,
                UserModel.is_deleted == False,
            )
        ).order_by(UserModel.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

# Usage
@router.get("/users/email/{email}")
async def get_user_by_email(
    email: str,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    user = await repo.get_by_email(email)
    if not user:
        raise HTTPException(404, "User not found")
    return user
```

---

## Unit of Work

### Basic Transaction

```python
from app.infrastructure.database.repositories.uow import UnitOfWork
from app.infrastructure.database.session import get_async_session_maker

session_maker = get_async_session_maker(settings)

async with UnitOfWork(session_maker) as uow:
    # All operations in single transaction
    user = UserModel(...)
    uow.session.add(user)
    
    await uow.session.flush()  # Get user.id without committing
    
    resume = ResumeModel(user_id=user.id, ...)
    uow.session.add(resume)
    
    # Commit all or rollback all
    await uow.commit()
```

### Complex Multi-Entity Transaction

```python
async def create_interview_setup(
    email: str,
    resume_data: dict,
    job_desc_data: dict,
) -> InterviewSessionModel:
    """Create user, resume, job desc, and session in single transaction."""
    
    async with UnitOfWork(session_maker) as uow:
        try:
            # Step 1: Create user
            user = UserModel(
                email=email,
                hashed_password=hash_password("temp"),
                role=UserRole.CANDIDATE,
            )
            uow.session.add(user)
            await uow.session.flush()
            
            # Step 2: Create resume
            resume = ResumeModel(
                user_id=user.id,
                file_path=resume_data["path"],
                parsed_content=resume_data["content"],
            )
            uow.session.add(resume)
            await uow.session.flush()
            
            # Step 3: Create job description
            job_desc = JobDescriptionModel(
                user_id=user.id,
                title=job_desc_data["title"],
                description=job_desc_data["description"],
            )
            uow.session.add(job_desc)
            await uow.session.flush()
            
            # Step 4: Create interview session
            session = InterviewSessionModel(
                user_id=user.id,
                resume_id=resume.id,
                job_description_id=job_desc.id,
                interview_type=InterviewType.TECHNICAL,
                status=SessionStatus.PENDING,
            )
            uow.session.add(session)
            
            # Commit all
            await uow.commit()
            return session
            
        except Exception as e:
            # Automatic rollback on exception
            await uow.rollback()
            raise
```

### Manual Rollback

```python
async with UnitOfWork(session_maker) as uow:
    user = UserModel(...)
    uow.session.add(user)
    
    # Conditional rollback
    if not is_valid(user):
        await uow.rollback()
        raise ValueError("Invalid user data")
    
    await uow.commit()
```

---

## Migrations

### Create Migration

```bash
# Auto-generate from model changes
alembic revision --autogenerate -m "Add job_description table"

# Manual migration (for data operations)
alembic revision -m "Seed default roles"
```

### Edit Generated Migration

```python
# alembic/versions/xxxx_add_feature.py

def upgrade() -> None:
    # Add column
    op.add_column('users', sa.Column('phone', sa.String(20), nullable=True))
    
    # Create index
    op.create_index('idx_users_phone', 'users', ['phone'])
    
    # Execute raw SQL
    op.execute("""
        UPDATE users 
        SET phone = '+1-000-000-0000' 
        WHERE phone IS NULL
    """)

def downgrade() -> None:
    # Reverse operations
    op.drop_index('idx_users_phone')
    op.drop_column('users', 'phone')
```

### Apply Migrations

```bash
# Upgrade to latest
alembic upgrade head

# Upgrade one version
alembic upgrade +1

# Downgrade one version
alembic downgrade -1

# Go to specific version
alembic upgrade 0002

# Show current version
alembic current

# Show history
alembic history --verbose
```

### Merge Migration Branches

```bash
# When multiple branches exist
alembic merge -m "Merge branches" branch1 branch2
```

---

## Testing

### Unit Test Setup

```python
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

@pytest.fixture
async def in_memory_engine():
    """In-memory SQLite for fast unit tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    await engine.dispose()

@pytest.fixture
async def session(in_memory_engine):
    async with AsyncSession(in_memory_engine) as session:
        yield session

@pytest.mark.asyncio
async def test_create_user(session):
    repo = BaseRepository(session, UserModel)
    
    user = UserModel(email="test@example.com", ...)
    created = await repo.create(user)
    
    assert created.id is not None
    assert created.email == "test@example.com"
```

### Integration Test Setup

```python
# tests/conftest.py
import pytest_asyncio
from app.infrastructure.database.base import Base

@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Real PostgreSQL test database."""
    engine = create_async_engine(
        "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_test"
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()

@pytest_asyncio.fixture
async def db_session(test_engine):
    """Transaction rollback per test."""
    async with test_engine.connect() as connection:
        async with connection.begin() as transaction:
            session = AsyncSession(bind=connection)
            yield session
            await transaction.rollback()
```

### Run Tests

```bash
# All tests
pytest

# Specific test file
pytest tests/unit/infrastructure/database/test_base_repository.py

# Specific test
pytest tests/unit/infrastructure/database/test_base_repository.py::TestCreate::test_create_single_entity

# With coverage
pytest --cov=app --cov-report=html

# Parallel execution
pytest -n auto

# Verbose output
pytest -v
```

---

## Troubleshooting

### Enable SQL Logging

```python
# In engine creation
engine = create_async_engine(
    database_url,
    echo=True,  # Log all SQL
)
```

### Check Active Connections

```sql
-- PostgreSQL
SELECT * FROM pg_stat_activity WHERE datname = 'ai_interview_dev';

-- Kill hanging connection
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid = 12345;
```

### Reset Database

```bash
# Drop and recreate
docker-compose down -v
docker-compose up -d db

# Run migrations
alembic upgrade head
```

### Check Migration Status

```bash
# Current version
alembic current

# Pending migrations
alembic history --verbose | grep "head"

# Show SQL without applying
alembic upgrade head --sql
```

### Fix Alembic State

```bash
# Mark current DB as specific version (dangerous!)
alembic stamp head

# Or specific version
alembic stamp 0002
```

### Connection Pool Exhausted

```python
# Increase pool size in engine.py
engine = create_async_engine(
    database_url,
    pool_size=20,        # Default: 10
    max_overflow=40,     # Default: 20
)
```

### Slow Queries

```sql
-- Enable slow query log (PostgreSQL)
ALTER SYSTEM SET log_min_duration_statement = 1000;  -- Log queries > 1s
SELECT pg_reload_conf();

-- View slow queries
SELECT * FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;
```

### Check Index Usage

```sql
-- Unused indexes
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;

-- Missing indexes (sequential scans)
SELECT
    schemaname,
    tablename,
    seq_scan,
    seq_tup_read,
    idx_scan,
    seq_tup_read / seq_scan AS avg_seq_read
FROM pg_stat_user_tables
WHERE seq_scan > 0
ORDER BY seq_tup_read DESC;
```

---

## Quick Commands Cheat Sheet

```bash
# Docker
docker-compose up -d db                    # Start database
docker-compose down -v                     # Stop and remove volumes
docker-compose logs -f db                  # View logs

# Migrations
alembic revision --autogenerate -m "msg"   # Create migration
alembic upgrade head                       # Apply all migrations
alembic downgrade -1                       # Rollback one
alembic current                            # Show current version
alembic history                            # Show history

# Testing
pytest                                     # Run all tests
pytest tests/unit                          # Unit tests only
pytest tests/integration                   # Integration tests only
pytest -v                                  # Verbose
pytest -n auto                             # Parallel
pytest --cov=app                           # With coverage

# Database
psql -U postgres -d ai_interview_dev       # Connect to DB
\dt                                        # List tables
\d users                                   # Describe table
\di                                        # List indexes
```

---

## Best Practices Summary

✅ **DO:**
- Use `BaseRepository` for standard CRUD
- Use `UnitOfWork` for multi-entity transactions
- Always paginate large result sets
- Use eager loading to avoid N+1 queries
- Write both upgrade and downgrade migrations
- Use soft delete by default
- Add indexes for foreign keys and common filters

❌ **DON'T:**
- Use string interpolation in queries (SQL injection)
- Forget to commit transactions
- Load entire tables into memory
- Modify applied migrations
- Store sensitive data unencrypted
- Leave sessions open after use
- Skip migration testing

---

## Support

For issues or questions:
1. Check [DATABASE_ARCHITECTURE.md](./DATABASE_ARCHITECTURE.md)
2. Review error logs
3. Check Alembic migration history
4. Verify database connectivity
5. Contact backend team
