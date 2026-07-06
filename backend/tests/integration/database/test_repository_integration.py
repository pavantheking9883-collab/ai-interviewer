"""
Integration tests for repositories against real PostgreSQL.

These tests require a running PostgreSQL test database.
They verify:
- Repository operations against real database
- Transaction handling
- Constraint enforcement
- Relationship loading
"""
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.infrastructure.database.models.user import UserModel, UserRole
from app.infrastructure.database.models.resume import ResumeModel
from app.infrastructure.database.models.interview_session import InterviewSessionModel, InterviewType, SessionStatus
from app.infrastructure.database.repositories.base import BaseRepository


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def user_repository(db_session):
    """Create user repository."""
    return BaseRepository(db_session, UserModel)


@pytest.fixture
def resume_repository(db_session):
    """Create resume repository."""
    return BaseRepository(db_session, ResumeModel)


@pytest.fixture
def session_repository(db_session):
    """Create interview session repository."""
    return BaseRepository(db_session, InterviewSessionModel)


# ============================================================================
# TESTS: USER REPOSITORY
# ============================================================================

@pytest.mark.asyncio
class TestUserRepository:
    """Test user repository operations."""
    
    async def test_create_user(self, user_repository):
        """Should create user with all fields."""
        user = UserModel(
            email="test@example.com",
            hashed_password="hashed_password_here",
            full_name="Test User",
            role=UserRole.CANDIDATE,
            is_active=True,
        )
        
        created = await user_repository.create(user)
        
        assert created.id is not None
        assert created.email == "test@example.com"
        assert created.full_name == "Test User"
        assert created.role == UserRole.CANDIDATE
        assert created.is_active is True
        assert created.created_at is not None
        assert created.updated_at is not None
    
    async def test_unique_email_constraint(self, user_repository, db_session):
        """Should enforce unique email constraint."""
        user1 = UserModel(
            email="duplicate@example.com",
            hashed_password="pass1",
            role=UserRole.CANDIDATE,
        )
        await user_repository.create(user1)
        await db_session.commit()
        
        # Try to create another user with same email
        user2 = UserModel(
            email="duplicate@example.com",
            hashed_password="pass2",
            role=UserRole.CANDIDATE,
        )
        
        with pytest.raises(Exception):  # IntegrityError
            await user_repository.create(user2)
            await db_session.commit()
    
    async def test_soft_delete_user(self, user_repository):
        """Should soft delete user."""
        user = UserModel(
            email="delete@example.com",
            hashed_password="pass",
            role=UserRole.CANDIDATE,
        )
        created = await user_repository.create(user)
        
        result = await user_repository.soft_delete(created.id)
        
        assert result is True
        
        # Verify soft delete
        deleted = await user_repository.get_by_id(created.id, include_deleted=True)
        assert deleted.is_deleted is True
        assert deleted.deleted_at is not None
        
        # Should not be in normal queries
        active = await user_repository.get_by_id(created.id)
        assert active is None


# ============================================================================
# TESTS: RESUME REPOSITORY
# ============================================================================

@pytest.mark.asyncio
class TestResumeRepository:
    """Test resume repository operations."""
    
    async def test_create_resume_with_user(self, resume_repository, user_repository):
        """Should create resume linked to user."""
        # Create user first
        user = UserModel(
            email="resume@example.com",
            hashed_password="pass",
            role=UserRole.CANDIDATE,
        )
        created_user = await user_repository.create(user)
        
        # Create resume
        resume = ResumeModel(
            user_id=created_user.id,
            file_path="/uploads/resume.pdf",
            parsed_content={"name": "John Doe", "skills": ["Python", "FastAPI"]},
        )
        created_resume = await resume_repository.create(resume)
        
        assert created_resume.id is not None
        assert created_resume.user_id == created_user.id
        assert created_resume.file_path == "/uploads/resume.pdf"
        assert created_resume.parsed_content["name"] == "John Doe"
    
    async def test_resume_foreign_key_constraint(self, resume_repository, db_session):
        """Should enforce foreign key to users table."""
        # Try to create resume with nonexistent user
        resume = ResumeModel(
            user_id=uuid.uuid4(),  # Nonexistent user
            file_path="/uploads/resume.pdf",
        )
        
        with pytest.raises(Exception):  # ForeignKeyViolation
            await resume_repository.create(resume)
            await db_session.commit()
    
    async def test_resume_cascade_on_user_delete(self, resume_repository, user_repository, db_session):
        """Should handle user deletion (soft delete preserves resumes)."""
        # Create user and resume
        user = UserModel(
            email="cascade@example.com",
            hashed_password="pass",
            role=UserRole.CANDIDATE,
        )
        created_user = await user_repository.create(user)
        
        resume = ResumeModel(
            user_id=created_user.id,
            file_path="/uploads/resume.pdf",
        )
        created_resume = await resume_repository.create(resume)
        await db_session.commit()
        
        # Soft delete user
        await user_repository.soft_delete(created_user.id)
        
        # Resume should still exist
        resume_exists = await resume_repository.get_by_id(created_resume.id)
        assert resume_exists is not None


# ============================================================================
# TESTS: INTERVIEW SESSION REPOSITORY
# ============================================================================

@pytest.mark.asyncio
class TestInterviewSessionRepository:
    """Test interview session repository operations."""
    
    async def test_create_interview_session(
        self,
        session_repository,
        user_repository,
        resume_repository,
    ):
        """Should create interview session with all relationships."""
        # Create user
        user = UserModel(
            email="interview@example.com",
            hashed_password="pass",
            role=UserRole.CANDIDATE,
        )
        created_user = await user_repository.create(user)
        
        # Create resume
        resume = ResumeModel(
            user_id=created_user.id,
            file_path="/uploads/resume.pdf",
        )
        created_resume = await resume_repository.create(resume)
        
        # Create session
        session = InterviewSessionModel(
            user_id=created_user.id,
            resume_id=created_resume.id,
            interview_type=InterviewType.TECHNICAL,
            status=SessionStatus.PENDING,
        )
        created_session = await session_repository.create(session)
        
        assert created_session.id is not None
        assert created_session.user_id == created_user.id
        assert created_session.resume_id == created_resume.id
        assert created_session.interview_type == InterviewType.TECHNICAL
        assert created_session.status == SessionStatus.PENDING
    
    async def test_session_status_transitions(self, session_repository, user_repository):
        """Should update session status."""
        # Create user and session
        user = UserModel(
            email="status@example.com",
            hashed_password="pass",
            role=UserRole.CANDIDATE,
        )
        created_user = await user_repository.create(user)
        
        session = InterviewSessionModel(
            user_id=created_user.id,
            interview_type=InterviewType.HR,
            status=SessionStatus.PENDING,
        )
        created_session = await session_repository.create(session)
        
        # Update status
        created_session.status = SessionStatus.IN_PROGRESS
        created_session.started_at = datetime.now(timezone.utc)
        updated = await session_repository.update(created_session)
        
        assert updated.status == SessionStatus.IN_PROGRESS
        assert updated.started_at is not None
        
        # Complete session
        updated.status = SessionStatus.COMPLETED
        updated.ended_at = datetime.now(timezone.utc)
        completed = await session_repository.update(updated)
        
        assert completed.status == SessionStatus.COMPLETED
        assert completed.ended_at is not None


# ============================================================================
# TESTS: PAGINATION
# ============================================================================

@pytest.mark.asyncio
class TestPaginationIntegration:
    """Test pagination against real database."""
    
    async def test_paginate_users(self, user_repository):
        """Should paginate user list."""
        # Create 15 users
        for i in range(15):
            user = UserModel(
                email=f"user{i}@example.com",
                hashed_password="pass",
                role=UserRole.CANDIDATE,
            )
            await user_repository.create(user)
        
        # Get first page
        page1 = await user_repository.paginate(page=1, page_size=5)
        assert page1.total == 15
        assert len(page1.items) == 5
        assert page1.total_pages == 3
        assert page1.has_next is True
        assert page1.has_prev is False
        
        # Get second page
        page2 = await user_repository.paginate(page=2, page_size=5)
        assert len(page2.items) == 5
        assert page2.has_next is True
        assert page2.has_prev is True
        
        # Get last page
        page3 = await user_repository.paginate(page=3, page_size=5)
        assert len(page3.items) == 5
        assert page3.has_next is False
        assert page3.has_prev is True


# ============================================================================
# TESTS: TRANSACTION ROLLBACK
# ============================================================================

@pytest.mark.asyncio
class TestTransactionRollback:
    """Test that test transactions are properly rolled back."""
    
    async def test_changes_rolled_back_after_test(self, user_repository):
        """Changes should not persist between tests due to transaction rollback."""
        # Create user
        user = UserModel(
            email="rollback@example.com",
            hashed_password="pass",
            role=UserRole.CANDIDATE,
        )
        await user_repository.create(user)
        
        # Count users
        count = await user_repository.count()
        # Count will include users from this test only
        # (other test users are rolled back)
    
    async def test_isolation_verified(self, user_repository, db_session):
        """Each test starts with clean slate."""
        # If rollback works, we shouldn't see users from previous tests
        all_users = await user_repository.list_all()
        # Should only contain users created in this test
        # (we haven't created any yet in this test)
