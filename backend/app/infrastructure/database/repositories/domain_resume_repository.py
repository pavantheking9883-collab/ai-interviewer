"""
Resume Domain Repository Implementation
"""
from uuid import UUID

from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.resume import Resume
from app.domain.repositories.resume_repository import IResumeRepository
from app.infrastructure.database.models.resume import ResumeModel
from app.infrastructure.database.mappers.resume_mapper import ResumeMapper


class ResumeRepository(IResumeRepository):
    """Concrete implementation of Resume repository."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.mapper = ResumeMapper()
    
    async def create(self, entity: Resume) -> Resume:
        model = self.mapper.to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> Resume | None:
        stmt = select(ResumeModel).where(
            and_(ResumeModel.id == entity_id, ResumeModel.is_deleted == False)
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def update(self, entity: Resume) -> Resume:
        stmt = select(ResumeModel).where(ResumeModel.id == entity.id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            raise ValueError(f"Resume with ID {entity.id} not found")
        
        self.mapper.update_model(entity, model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        stmt = select(ResumeModel).where(
            and_(ResumeModel.id == entity_id, ResumeModel.is_deleted == False)
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return False
        
        model.is_deleted = True
        await self.session.flush()
        return True
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[Resume]:
        stmt = (
            select(ResumeModel)
            .where(ResumeModel.is_deleted == False)
            .order_by(desc(ResumeModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def count(self) -> int:
        stmt = select(ResumeModel).where(ResumeModel.is_deleted == False)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def get_by_user_id(self, user_id: UUID, skip: int = 0, limit: int = 100) -> list[Resume]:
        stmt = (
            select(ResumeModel)
            .where(and_(ResumeModel.user_id == user_id, ResumeModel.is_deleted == False))
            .order_by(desc(ResumeModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_latest_by_user_id(self, user_id: UUID) -> Resume | None:
        stmt = (
            select(ResumeModel)
            .where(and_(ResumeModel.user_id == user_id, ResumeModel.is_deleted == False))
            .order_by(desc(ResumeModel.created_at))
            .limit(1)
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def delete_by_user_id(self, user_id: UUID) -> int:
        stmt = select(ResumeModel).where(
            and_(ResumeModel.user_id == user_id, ResumeModel.is_deleted == False)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        
        for model in models:
            model.is_deleted = True
        
        await self.session.flush()
        return len(models)
