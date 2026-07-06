"""
User Domain Repository Implementation

Concrete implementation of IUserRepository using SQLAlchemy and mappers.
"""
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import User
from app.domain.repositories.user_repository import IUserRepository
from app.domain.value_objects import Email
from app.infrastructure.database.models.user import UserModel
from app.infrastructure.database.mappers.user_mapper import UserMapper


class UserRepository(IUserRepository):
    """Concrete implementation of User repository."""
    
    def __init__(self, session: AsyncSession):
        """
        Initialize repository.
        
        Args:
            session: SQLAlchemy async session
        """
        self.session = session
        self.mapper = UserMapper()
    
    async def create(self, entity: User) -> User:
        """Create a new user."""
        model = self.mapper.to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> User | None:
        """Get user by ID."""
        stmt = select(UserModel).where(
            and_(
                UserModel.id == entity_id,
                UserModel.is_deleted == False
            )
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return None
        
        return self.mapper.to_entity(model)
    
    async def update(self, entity: User) -> User:
        """Update existing user."""
        stmt = select(UserModel).where(UserModel.id == entity.id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            raise ValueError(f"User with ID {entity.id} not found")
        
        self.mapper.update_model(entity, model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        """Soft delete user."""
        stmt = select(UserModel).where(
            and_(
                UserModel.id == entity_id,
                UserModel.is_deleted == False
            )
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return False
        
        model.is_deleted = True
        await self.session.flush()
        return True
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[User]:
        """List all users with pagination."""
        stmt = (
            select(UserModel)
            .where(UserModel.is_deleted == False)
            .order_by(UserModel.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [self.mapper.to_entity(model) for model in models]
    
    async def count(self) -> int:
        """Count total users."""
        stmt = select(UserModel).where(UserModel.is_deleted == False)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def get_by_email(self, email: Email) -> User | None:
        """Find user by email."""
        stmt = select(UserModel).where(
            and_(
                UserModel.email == str(email),
                UserModel.is_deleted == False
            )
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return None
        
        return self.mapper.to_entity(model)
    
    async def exists_by_email(self, email: Email) -> bool:
        """Check if user with email exists."""
        user = await self.get_by_email(email)
        return user is not None
    
    async def get_active_users(self, skip: int = 0, limit: int = 100) -> list[User]:
        """Get all active users."""
        stmt = (
            select(UserModel)
            .where(
                and_(
                    UserModel.is_active == True,
                    UserModel.is_deleted == False
                )
            )
            .order_by(UserModel.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [self.mapper.to_entity(model) for model in models]
    
    async def get_by_role(self, role: str, skip: int = 0, limit: int = 100) -> list[User]:
        """Get users by role."""
        orm_role = {"candidate": "user", "admin": "admin"}.get(role, role)
        stmt = (
            select(UserModel)
            .where(
                and_(
                    UserModel.role == orm_role,
                    UserModel.is_deleted == False
                )
            )
            .order_by(UserModel.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [self.mapper.to_entity(model) for model in models]
