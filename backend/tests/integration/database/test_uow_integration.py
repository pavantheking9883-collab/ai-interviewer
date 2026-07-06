"""
Integration tests for Unit of Work against real PostgreSQL.

Tests transaction management, commit, rollback, and multi-repository
coordination against real database.
"""
import uuid

import pytest
from sqlalchemy import select

from app.infrastructure.database.models.user import UserModel, UserRole
from app.infrastructure.database.models.resume import ResumeModel
from app.infrastructure.database.models.interview_session import (
    InterviewSessionModel,
    InterviewType,
    SessionStatus,
)
from app.infrastructure.database.repositories.uow import UnitOfWork
from app.infrastructure.database.session import get_async_session_maker


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def session_maker(test_settings):
    """Get session maker for UoW tests."""
    return get_async_session_maker(test_settings)


# ============================================================================
# TESTS: BASIC COMMIT/ROLLBACK
# ============================================================================

@pytest.mark.asyncio
class TestUnitOfWorkBasics:
    """Test basic UoW operations."""
    
    async def test_commit_persists_changes(self, session_maker, db_session):
        """Should persist changes after commit."""
        user_id = None
        
        # Create user in UoW
        async with UnitOfWork(session_maker) as uow:
            user = UserModel(
                email="commit@example.com",
                hashed_password="pass",
                role=UserRole.CANDIDATE,
            )
            uow.session.add(user)
            await uow.commit()
            user_id = user.id
        
        # Verify in separate session
        result = await db_session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        persisted = result.scalar_one_or_none()
        
        assert persisted is not None
        assert persisted.email == "commit@example.com"
    
    async def test_rollback_discards_changes(self, session_maker, db_session):
        """Should discard changes after rollback."""
        async with UnitOfWork(session_maker) as uow:
            user = UserModel(
                email="rollback@example.com",
                hashed_password="pass",
                role=UserRole.CANDIDATE,
            )
            uow.session.add(user)
            await uow.rollback()
        
        # Verify nothing persisted
        result = await db_session.execute(
            select(UserModel).where(UserModel.email == "rollback@example.com")
        )
        persisted = result.scalar_one_or_none()
        
        assert persisted is None
    
    async def test_exception_triggers_rollback(self, session_maker, db_session):
        """Should rollback on exception."""
        try:
            async with UnitOfWork(session_maker) as uow:
                user = UserModel(
                    email="exception@example.com",
                    hashed_password="pass",
                    role=UserRole.CANDIDATE,
                )
                uow.session.add(user)
                raise ValueError("Simulated error")
        except ValueError:
            pass
        
        # Verify nothing persisted
        result = await db_session.execute(
            select(UserModel).where(UserModel.email == "exception@example.com")
        )
        persisted = result.scalar_one_or_none()
        
        assert persisted is None


# ============================================================================
# TESTS: MULTI-ENTITY TRANSACTIONS
# ============================================================================

@pytest.mark.asyncio
class TestMultiEntityTransactions:
    """Test transactions with multiple entities."""
    
    async def test_atomic_multi_entity_create(self, session_maker, db_session):
        """Should create multiple entities atomically."""
        user_id = None
        resume_id = None
        
        async with UnitOfWork(session_maker) as uow:
            # Create user
            user = UserModel(
                email="atomic@example.com",
                hashed_password="pass",
                role=UserRole.CANDIDATE,
            )
            uow.session.add(user)
            await uow.session.flush()  # Get user.id
            user_id = user.id
            
            # Create resume
            resume = ResumeModel(
                user_id=user.id,
                file_path="/uploads/atomic.pdf",
            )
            uow.session.add(resume)
            await uow.session.flush()
            resume_id = resume.id
            
            # Create interview session
            session = InterviewSessionModel(
                user_id=user.id,
                resume_id=resume.id,
                interview_type=InterviewType.TECHNICAL,
                status=SessionStatus.PENDING,
            )
            uow.session.add(session)
            
            await uow.commit()
        
        # Verify all persisted
        user_result = await db_session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        assert user_result.scalar_one_or_none() is not None
        
        resume_result = await db_session.execute(
            select(ResumeModel).where(ResumeModel.id == resume_id)
        )
        assert resume_result.scalar_one_or_none() is not None
    
    async def test_partial_rollback_on_error(self, session_maker, db_session):
        """Should rollback all changes if any operation fails."""
        user_id = uuid.uuid4()
        
        try:
            async with UnitOfWork(session_maker) as uow:
                # Create user
                user = UserModel(
                    id=user_id,
                    email="partial@example.com",
                    hashed_password="pass",
                    role=UserRole.CANDIDATE,
                )
                uow.session.add(user)
                await uow.session.flush()
                
                # Try to create resume with invalid user_id
                resume = ResumeModel(
                    user_id=uuid.uuid4(),  # Nonexistent user
                    file_path="/uploads/fail.pdf",
                )
                uow.session.add(resume)
                
                await uow.commit()  # Should fail
        except Exception:
            pass
        
        # Verify user was also rolled back
        user_result = await db_session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        assert user_result.scalar_one_or_none() is None


# ============================================================================
# TESTS: NESTED UOW (SAVEPOINTS)
# ============================================================================

@pytest.mark.asyncio
class TestNestedTransactions:
    """Test nested transaction support via savepoints."""
    
    async def test_nested_uow_independent_commits(self, session_maker, db_session):
        """Should support independent nested commits."""
        outer_user_id = None
        inner_user_id = None
        
        async with UnitOfWork(session_maker) as outer_uow:
            # Outer transaction
            outer_user = UserModel(
                email="outer@example.com",
                hashed_password="pass",
                role=UserRole.CANDIDATE,
            )
            outer_uow.session.add(outer_user)
            await outer_uow.session.flush()
            outer_user_id = outer_user.id
            
            # Inner transaction (savepoint)
            async with UnitOfWork(session_maker) as inner_uow:
                inner_user = UserModel(
                    email="inner@example.com",
                    hashed_password="pass",
                    role=UserRole.CANDIDATE,
                )
                inner_uow.session.add(inner_user)
                await inner_uow.session.flush()
                inner_user_id = inner_user.id
                await inner_uow.commit()
            
            await outer_uow.commit()
        
        # Both should persist
        outer_result = await db_session.execute(
            select(UserModel).where(UserModel.id == outer_user_id)
        )
        assert outer_result.scalar_one_or_none() is not None
        
        inner_result = await db_session.execute(
            select(UserModel).where(UserModel.id == inner_user_id)
        )
        assert inner_result.scalar_one_or_none() is not None


# ============================================================================
# TESTS: CONCURRENT ACCESS
# ============================================================================

@pytest.mark.asyncio
class TestConcurrentAccess:
    """Test concurrent UoW access patterns."""
    
    async def test_separate_uow_instances_isolated(self, session_maker):
        """Separate UoW instances should be isolated."""
        async with UnitOfWork(session_maker) as uow1:
            async with UnitOfWork(session_maker) as uow2:
                # Create user in uow1
                user1 = UserModel(
                    email="uow1@example.com",
                    hashed_password="pass",
                    role=UserRole.CANDIDATE,
                )
                uow1.session.add(user1)
                await uow1.session.flush()
                
                # Create user in uow2
                user2 = UserModel(
                    email="uow2@example.com",
                    hashed_password="pass",
                    role=UserRole.CANDIDATE,
                )
                uow2.session.add(user2)
                await uow2.session.flush()
                
                # Each UoW can see its own uncommitted changes
                result1 = await uow1.session.execute(
                    select(UserModel).where(UserModel.email == "uow1@example.com")
                )
                assert result1.scalar_one_or_none() is not None
                
                result2 = await uow2.session.execute(
                    select(UserModel).where(UserModel.email == "uow2@example.com")
                )
                assert result2.scalar_one_or_none() is not None
                
                # But not the other's changes
                cross_result1 = await uow1.session.execute(
                    select(UserModel).where(UserModel.email == "uow2@example.com")
                )
                assert cross_result1.scalar_one_or_none() is None


# ============================================================================
# TESTS: REFRESH OPERATIONS
# ============================================================================

@pytest.mark.asyncio
class TestRefreshOperations:
    """Test entity refresh operations."""
    
    async def test_refresh_after_external_update(self, session_maker, db_session):
        """Should refresh entity with external changes."""
        # Create user
        user = UserModel(
            email="refresh@example.com",
            hashed_password="original",
            role=UserRole.CANDIDATE,
        )
        db_session.add(user)
        await db_session.commit()
        user_id = user.id
        
        async with UnitOfWork(session_maker) as uow:
            # Load user
            result = await uow.session.execute(
                select(UserModel).where(UserModel.id == user_id)
            )
            loaded = result.scalar_one()
            
            # Update externally
            external_result = await db_session.execute(
                select(UserModel).where(UserModel.id == user_id)
            )
            external = external_result.scalar_one()
            external.hashed_password = "modified"
            await db_session.commit()
            
            # Refresh
            await uow.refresh(loaded)
            
            assert loaded.hashed_password == "modified"


# ============================================================================
# TESTS: COMPLEX BUSINESS TRANSACTIONS
# ============================================================================

@pytest.mark.asyncio
class TestComplexTransactions:
    """Test complex multi-step business transactions."""
    
    async def test_complete_interview_setup_transaction(self, session_maker, db_session):
        """Should handle complete interview setup in single transaction."""
        session_id = None
        
        async with UnitOfWork(session_maker) as uow:
            # Step 1: Create user
            user = UserModel(
                email="complete@example.com",
                hashed_password="pass",
                full_name="Complete Test",
                role=UserRole.CANDIDATE,
            )
            uow.session.add(user)
            await uow.session.flush()
            
            # Step 2: Upload resume
            resume = ResumeModel(
                user_id=user.id,
                file_path="/uploads/complete.pdf",
                parsed_content={
                    "name": "Complete Test",
                    "skills": ["Python", "FastAPI"],
                    "experience": "5 years",
                },
            )
            uow.session.add(resume)
            await uow.session.flush()
            
            # Step 3: Create interview session
            session = InterviewSessionModel(
                user_id=user.id,
                resume_id=resume.id,
                interview_type=InterviewType.TECHNICAL,
                status=SessionStatus.PENDING,
            )
            uow.session.add(session)
            await uow.session.flush()
            session_id = session.id
            
            # Commit all
            await uow.commit()
        
        # Verify complete setup
        result = await db_session.execute(
            select(InterviewSessionModel).where(InterviewSessionModel.id == session_id)
        )
        persisted_session = result.scalar_one()
        
        assert persisted_session is not None
        assert persisted_session.user_id is not None
        assert persisted_session.resume_id is not None
        assert persisted_session.status == SessionStatus.PENDING
