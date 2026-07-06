"""
Unit tests for BaseRepository.

Tests CRUD operations, soft delete, pagination without real database.
Uses in-memory SQLite for fast isolated tests.
"""
import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy import String
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.infrastructure.database.repositories.base import BaseRepository


# ============================================================================
# TEST MODEL
# ============================================================================

class TestModel(Base):
    """Simple test model for repository tests."""
    __tablename__ = "test_items"
    
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[int] = mapped_column(default=0)
    is_deleted: Mapped[bool] = mapped_column(default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)


class TestRepository(BaseRepository[TestModel]):
    """Test repository implementation."""
    pass


# ============================================================================
# FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def in_memory_engine():
    """Create in-memory SQLite engine for fast unit tests."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    await engine.dispose()


@pytest_asyncio.fixture
async def session(in_memory_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test session."""
    async_session_maker = async_sessionmaker(
        bind=in_memory_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with async_session_maker() as session:
        yield session


@pytest_asyncio.fixture
async def repository(session: AsyncSession) -> TestRepository:
    """Create test repository."""
    return TestRepository(session, TestModel)


# ============================================================================
# TESTS: CREATE
# ============================================================================

@pytest.mark.asyncio
class TestCreate:
    """Test create operations."""
    
    async def test_create_single_entity(self, repository: TestRepository):
        """Should create a new entity."""
        entity = TestModel(name="test-1", value=100)
        
        result = await repository.create(entity)
        
        assert result.id is not None
        assert result.name == "test-1"
        assert result.value == 100
        assert result.is_deleted is False
    
    async def test_create_with_explicit_id(self, repository: TestRepository):
        """Should create entity with provided UUID."""
        entity_id = uuid.uuid4()
        entity = TestModel(id=entity_id, name="test-2", value=200)
        
        result = await repository.create(entity)
        
        assert result.id == entity_id


# ============================================================================
# TESTS: READ
# ============================================================================

@pytest.mark.asyncio
class TestRead:
    """Test read operations."""
    
    async def test_get_by_id_existing(self, repository: TestRepository):
        """Should retrieve entity by ID."""
        entity = TestModel(name="test-1", value=100)
        created = await repository.create(entity)
        
        result = await repository.get_by_id(created.id)
        
        assert result is not None
        assert result.id == created.id
        assert result.name == "test-1"
    
    async def test_get_by_id_nonexistent(self, repository: TestRepository):
        """Should return None for nonexistent ID."""
        result = await repository.get_by_id(uuid.uuid4())
        
        assert result is None
    
    async def test_get_by_id_soft_deleted(self, repository: TestRepository):
        """Should not return soft-deleted entity by default."""
        entity = TestModel(name="test-1", value=100)
        created = await repository.create(entity)
        
        await repository.soft_delete(created.id)
        result = await repository.get_by_id(created.id)
        
        assert result is None
    
    async def test_get_by_id_include_deleted(self, repository: TestRepository):
        """Should return soft-deleted entity when include_deleted=True."""
        entity = TestModel(name="test-1", value=100)
        created = await repository.create(entity)
        
        await repository.soft_delete(created.id)
        result = await repository.get_by_id(created.id, include_deleted=True)
        
        assert result is not None
        assert result.is_deleted is True
        assert result.deleted_at is not None
    
    async def test_list_all(self, repository: TestRepository):
        """Should list all non-deleted entities."""
        await repository.create(TestModel(name="test-1", value=100))
        await repository.create(TestModel(name="test-2", value=200))
        await repository.create(TestModel(name="test-3", value=300))
        
        results = await repository.list_all()
        
        assert len(results) == 3
        assert all(not r.is_deleted for r in results)
    
    async def test_list_all_exclude_soft_deleted(self, repository: TestRepository):
        """Should exclude soft-deleted entities by default."""
        e1 = await repository.create(TestModel(name="test-1", value=100))
        await repository.create(TestModel(name="test-2", value=200))
        await repository.soft_delete(e1.id)
        
        results = await repository.list_all()
        
        assert len(results) == 1
        assert results[0].name == "test-2"
    
    async def test_list_all_include_deleted(self, repository: TestRepository):
        """Should include soft-deleted when include_deleted=True."""
        e1 = await repository.create(TestModel(name="test-1", value=100))
        await repository.create(TestModel(name="test-2", value=200))
        await repository.soft_delete(e1.id)
        
        results = await repository.list_all(include_deleted=True)
        
        assert len(results) == 2


# ============================================================================
# TESTS: UPDATE
# ============================================================================

@pytest.mark.asyncio
class TestUpdate:
    """Test update operations."""
    
    async def test_update_existing_entity(self, repository: TestRepository):
        """Should update entity fields."""
        entity = await repository.create(TestModel(name="test-1", value=100))
        
        entity.name = "updated"
        entity.value = 999
        result = await repository.update(entity)
        
        assert result.name == "updated"
        assert result.value == 999
    
    async def test_update_preserves_id(self, repository: TestRepository):
        """Should not change entity ID on update."""
        entity = await repository.create(TestModel(name="test-1", value=100))
        original_id = entity.id
        
        entity.value = 200
        result = await repository.update(entity)
        
        assert result.id == original_id


# ============================================================================
# TESTS: DELETE
# ============================================================================

@pytest.mark.asyncio
class TestDelete:
    """Test delete operations."""
    
    async def test_soft_delete(self, repository: TestRepository):
        """Should soft delete entity."""
        entity = await repository.create(TestModel(name="test-1", value=100))
        
        result = await repository.soft_delete(entity.id)
        
        assert result is True
        
        # Verify soft delete
        deleted = await repository.get_by_id(entity.id, include_deleted=True)
        assert deleted.is_deleted is True
        assert deleted.deleted_at is not None
    
    async def test_soft_delete_nonexistent(self, repository: TestRepository):
        """Should return False for nonexistent entity."""
        result = await repository.soft_delete(uuid.uuid4())
        
        assert result is False
    
    async def test_soft_delete_already_deleted(self, repository: TestRepository):
        """Should return True even if already soft-deleted."""
        entity = await repository.create(TestModel(name="test-1", value=100))
        
        await repository.soft_delete(entity.id)
        result = await repository.soft_delete(entity.id)
        
        assert result is True
    
    async def test_hard_delete(self, repository: TestRepository):
        """Should permanently delete entity."""
        entity = await repository.create(TestModel(name="test-1", value=100))
        
        result = await repository.hard_delete(entity.id)
        
        assert result is True
        
        # Verify hard delete
        deleted = await repository.get_by_id(entity.id, include_deleted=True)
        assert deleted is None
    
    async def test_hard_delete_nonexistent(self, repository: TestRepository):
        """Should return False for nonexistent entity."""
        result = await repository.hard_delete(uuid.uuid4())
        
        assert result is False


# ============================================================================
# TESTS: PAGINATION
# ============================================================================

@pytest.mark.asyncio
class TestPagination:
    """Test pagination operations."""
    
    async def test_paginate_first_page(self, repository: TestRepository):
        """Should return first page of results."""
        for i in range(10):
            await repository.create(TestModel(name=f"test-{i}", value=i))
        
        result = await repository.paginate(page=1, page_size=3)
        
        assert result.total == 10
        assert result.page == 1
        assert result.page_size == 3
        assert result.total_pages == 4
        assert len(result.items) == 3
        assert result.has_next is True
        assert result.has_prev is False
    
    async def test_paginate_middle_page(self, repository: TestRepository):
        """Should return middle page with correct navigation."""
        for i in range(10):
            await repository.create(TestModel(name=f"test-{i}", value=i))
        
        result = await repository.paginate(page=2, page_size=3)
        
        assert result.page == 2
        assert len(result.items) == 3
        assert result.has_next is True
        assert result.has_prev is True
    
    async def test_paginate_last_page(self, repository: TestRepository):
        """Should return last page with remaining items."""
        for i in range(10):
            await repository.create(TestModel(name=f"test-{i}", value=i))
        
        result = await repository.paginate(page=4, page_size=3)
        
        assert result.page == 4
        assert len(result.items) == 1  # Only 1 item on last page
        assert result.has_next is False
        assert result.has_prev is True
    
    async def test_paginate_empty_results(self, repository: TestRepository):
        """Should return empty page for no results."""
        result = await repository.paginate(page=1, page_size=10)
        
        assert result.total == 0
        assert len(result.items) == 0
        assert result.total_pages == 0
        assert result.has_next is False
        assert result.has_prev is False
    
    async def test_paginate_exclude_soft_deleted(self, repository: TestRepository):
        """Should exclude soft-deleted from pagination."""
        for i in range(5):
            await repository.create(TestModel(name=f"test-{i}", value=i))
        
        entities = await repository.list_all()
        await repository.soft_delete(entities[0].id)
        await repository.soft_delete(entities[1].id)
        
        result = await repository.paginate(page=1, page_size=10)
        
        assert result.total == 3  # Only non-deleted
        assert len(result.items) == 3


# ============================================================================
# TESTS: COUNT
# ============================================================================

@pytest.mark.asyncio
class TestCount:
    """Test count operations."""
    
    async def test_count_all(self, repository: TestRepository):
        """Should count all non-deleted entities."""
        for i in range(5):
            await repository.create(TestModel(name=f"test-{i}", value=i))
        
        count = await repository.count()
        
        assert count == 5
    
    async def test_count_exclude_soft_deleted(self, repository: TestRepository):
        """Should exclude soft-deleted from count."""
        for i in range(5):
            await repository.create(TestModel(name=f"test-{i}", value=i))
        
        entities = await repository.list_all()
        await repository.soft_delete(entities[0].id)
        await repository.soft_delete(entities[1].id)
        
        count = await repository.count()
        
        assert count == 3
