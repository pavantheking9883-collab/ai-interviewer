"""
Unit tests for UnitOfWork.

Tests transaction management, commit, rollback without real database.
Uses in-memory SQLite for fast isolated tests.
"""
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import String, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.infrastructure.database.repositories.uow import UnitOfWork


# ============================================================================
# TEST MODEL
# ============================================================================

class UoWTestModel(Base):
    """Simple test model for UoW tests."""
    __tablename__ = "uow_test_items"
    
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[int] = mapped_column(default=0)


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
async def session_factory(in_memory_engine):
    """Create session factory."""
    return async_sessionmaker(
        bind=in_memory_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest_asyncio.fixture
async def session(session_factory) -> AsyncSession:
    """Create test session for verification queries."""
    async with session_factory() as session:
        yield session


# ============================================================================
# TESTS: BASIC UOW OPERATIONS
# ============================================================================

@pytest.mark.asyncio
class TestUnitOfWorkBasics:
    """Test basic UoW operations."""
    
    async def test_uow_context_manager(self, session_factory):
        """Should work as async context manager."""
        async with UnitOfWork(session_factory) as uow:
            assert uow.session is not None
            assert isinstance(uow.session, AsyncSession)
    
    async def test_uow_session_closed_after_exit(self, session_factory):
        """Should close session after context exit."""
        async with UnitOfWork(session_factory) as uow:
            session = uow.session
        
        # Session should be closed after context exit
        assert not session.is_active


# ============================================================================
# TESTS: COMMIT
# ============================================================================

@pytest.mark.asyncio
class TestCommit:
    """Test commit operations."""
    
    async def test_commit_persists_changes(self, session_factory, session: AsyncSession):
        """Should persist changes on commit."""
        # Create entity in UoW
        async with UnitOfWork(session_factory) as uow:
            entity = UoWTestModel(name="test-1", value=100)
            uow.session.add(entity)
            await uow.commit()
            entity_id = entity.id
        
        # Verify persistence in separate session
        result = await session.execute(
            select(UoWTestModel).where(UoWTestModel.id == entity_id)
        )
        persisted = result.scalar_one_or_none()
        
        assert persisted is not None
        assert persisted.name == "test-1"
        assert persisted.value == 100
    
    async def test_commit_multiple_entities(self, session_factory, session: AsyncSession):
        """Should commit multiple entities."""
        async with UnitOfWork(session_factory) as uow:
            uow.session.add(UoWTestModel(name="test-1", value=100))
            uow.session.add(UoWTestModel(name="test-2", value=200))
            uow.session.add(UoWTestModel(name="test-3", value=300))
            await uow.commit()
        
        # Verify all persisted
        result = await session.execute(select(UoWTestModel))
        all_entities = result.scalars().all()
        
        assert len(all_entities) == 3
    
    async def test_commit_updates(self, session_factory, session: AsyncSession):
        """Should persist updates on commit."""
        # Create entity
        entity = UoWTestModel(name="original", value=100)
        session.add(entity)
        await session.commit()
        entity_id = entity.id
        
        # Update in UoW
        async with UnitOfWork(session_factory) as uow:
            result = await uow.session.execute(
                select(UoWTestModel).where(UoWTestModel.id == entity_id)
            )
            entity = result.scalar_one()
            entity.name = "updated"
            entity.value = 999
            await uow.commit()
        
        # Verify update persisted
        result = await session.execute(
            select(UoWTestModel).where(UoWTestModel.id == entity_id)
        )
        updated = result.scalar_one()
        
        assert updated.name == "updated"
        assert updated.value == 999


# ============================================================================
# TESTS: ROLLBACK
# ============================================================================

@pytest.mark.asyncio
class TestRollback:
    """Test rollback operations."""
    
    async def test_rollback_discards_changes(self, session_factory, session: AsyncSession):
        """Should discard changes on rollback."""
        async with UnitOfWork(session_factory) as uow:
            entity = UoWTestModel(name="test-1", value=100)
            uow.session.add(entity)
            await uow.rollback()
        
        # Verify nothing persisted
        result = await session.execute(select(UoWTestModel))
        all_entities = result.scalars().all()
        
        assert len(all_entities) == 0
    
    async def test_rollback_on_exception(self, session_factory, session: AsyncSession):
        """Should rollback on exception."""
        try:
            async with UnitOfWork(session_factory) as uow:
                entity = UoWTestModel(name="test-1", value=100)
                uow.session.add(entity)
                raise ValueError("Simulated error")
        except ValueError:
            pass
        
        # Verify nothing persisted
        result = await session.execute(select(UoWTestModel))
        all_entities = result.scalars().all()
        
        assert len(all_entities) == 0
    
    async def test_explicit_rollback(self, session_factory, session: AsyncSession):
        """Should support explicit rollback call."""
        async with UnitOfWork(session_factory) as uow:
            entity = UoWTestModel(name="test-1", value=100)
            uow.session.add(entity)
            # Explicitly rollback instead of commit
            await uow.rollback()
        
        # Verify nothing persisted
        result = await session.execute(select(UoWTestModel))
        all_entities = result.scalars().all()
        
        assert len(all_entities) == 0


# ============================================================================
# TESTS: TRANSACTION ISOLATION
# ============================================================================

@pytest.mark.asyncio
class TestTransactionIsolation:
    """Test transaction isolation."""
    
    async def test_uncommitted_changes_not_visible(self, session_factory, session: AsyncSession):
        """Uncommitted changes should not be visible in other sessions."""
        async with UnitOfWork(session_factory) as uow:
            entity = UoWTestModel(name="test-1", value=100)
            uow.session.add(entity)
            # Not committed yet
            
            # Check in separate session
            result = await session.execute(select(UoWTestModel))
            all_entities = result.scalars().all()
            
            assert len(all_entities) == 0
            
            # Now commit
            await uow.commit()
        
        # Now should be visible
        result = await session.execute(select(UoWTestModel))
        all_entities = result.scalars().all()
        
        assert len(all_entities) == 1
    
    async def test_multiple_uow_instances_isolated(self, session_factory):
        """Multiple UoW instances should be isolated."""
        # Create two concurrent UoW instances
        async with UnitOfWork(session_factory) as uow1:
            async with UnitOfWork(session_factory) as uow2:
                # Add entity in uow1
                entity1 = UoWTestModel(name="uow1", value=100)
                uow1.session.add(entity1)
                
                # Add entity in uow2
                entity2 = UoWTestModel(name="uow2", value=200)
                uow2.session.add(entity2)
                
                # Neither committed yet - check isolation
                result1 = await uow1.session.execute(select(UoWTestModel))
                result2 = await uow2.session.execute(select(UoWTestModel))
                
                # Each UoW only sees its own changes
                entities1 = result1.scalars().all()
                entities2 = result2.scalars().all()
                
                assert len(entities1) == 1
                assert entities1[0].name == "uow1"
                
                assert len(entities2) == 1
                assert entities2[0].name == "uow2"


# ============================================================================
# TESTS: REFRESH
# ============================================================================

@pytest.mark.asyncio
class TestRefresh:
    """Test refresh operations."""
    
    async def test_refresh_entity(self, session_factory, session: AsyncSession):
        """Should refresh entity from database."""
        # Create entity
        entity = UoWTestModel(name="original", value=100)
        session.add(entity)
        await session.commit()
        entity_id = entity.id
        
        async with UnitOfWork(session_factory) as uow:
            # Load entity
            result = await uow.session.execute(
                select(UoWTestModel).where(UoWTestModel.id == entity_id)
            )
            loaded = result.scalar_one()
            
            # Modify in a different session
            result = await session.execute(
                select(UoWTestModel).where(UoWTestModel.id == entity_id)
            )
            external = result.scalar_one()
            external.name = "modified-externally"
            external.value = 999
            await session.commit()
            
            # Refresh to get updated values
            await uow.refresh(loaded)
            
            assert loaded.name == "modified-externally"
            assert loaded.value == 999
