"""
InterviewSession Domain Repository Implementation
"""
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.interview_session import InterviewSession
from app.domain.repositories.interview_session_repository import IInterviewSessionRepository
from app.domain.value_objects import InterviewType, SessionStatus
from app.infrastructure.database.models.interview_session import InterviewSessionModel
from app.infrastructure.database.mappers.interview_session_mapper import InterviewSessionMapper


class InterviewSessionRepository(IInterviewSessionRepository):
    """Concrete implementation of InterviewSession repository."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.mapper = InterviewSessionMapper()
    
    async def create(self, entity: InterviewSession) -> InterviewSession:
        model = self.mapper.to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> InterviewSession | None:
        stmt = select(InterviewSessionModel).where(
            and_(InterviewSessionModel.id == entity_id, InterviewSessionModel.is_deleted == False)
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def update(self, entity: InterviewSession) -> InterviewSession:
        stmt = select(InterviewSessionModel).where(InterviewSessionModel.id == entity.id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            raise ValueError(f"InterviewSession with ID {entity.id} not found")
        
        self.mapper.update_model(entity, model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        stmt = select(InterviewSessionModel).where(
            and_(InterviewSessionModel.id == entity_id, InterviewSessionModel.is_deleted == False)
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model is None:
            return False
        
        model.is_deleted = True
        await self.session.flush()
        return True
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[InterviewSession]:
        stmt = (
            select(InterviewSessionModel)
            .where(InterviewSessionModel.is_deleted == False)
            .order_by(desc(InterviewSessionModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def count(self) -> int:
        stmt = select(InterviewSessionModel).where(InterviewSessionModel.is_deleted == False)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def get_by_user_id(self, user_id: UUID, skip: int = 0, limit: int = 100) -> list[InterviewSession]:
        stmt = (
            select(InterviewSessionModel)
            .where(and_(InterviewSessionModel.user_id == user_id, InterviewSessionModel.is_deleted == False))
            .order_by(desc(InterviewSessionModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_by_status(self, status: SessionStatus, skip: int = 0, limit: int = 100) -> list[InterviewSession]:
        stmt = (
            select(InterviewSessionModel)
            .where(and_(
                InterviewSessionModel.status == ORMSessionStatus(status.value),
                InterviewSessionModel.is_deleted == False
            ))
            .order_by(desc(InterviewSessionModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_by_user_and_status(self, user_id: UUID, status: SessionStatus) -> list[InterviewSession]:
        stmt = (
            select(InterviewSessionModel)
            .where(and_(
                InterviewSessionModel.user_id == user_id,
                InterviewSessionModel.status == ORMSessionStatus(status.value),
                InterviewSessionModel.is_deleted == False
            ))
            .order_by(desc(InterviewSessionModel.created_at))
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_by_type(self, interview_type: InterviewType, skip: int = 0, limit: int = 100) -> list[InterviewSession]:
        stmt = (
            select(InterviewSessionModel)
            .where(and_(
                InterviewSessionModel.interview_type == ORMInterviewType(interview_type.value),
                InterviewSessionModel.is_deleted == False
            ))
            .order_by(desc(InterviewSessionModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_completed_after(self, after_date: datetime, skip: int = 0, limit: int = 100) -> list[InterviewSession]:
        stmt = (
            select(InterviewSessionModel)
            .where(and_(
                InterviewSessionModel.status == ORMSessionStatus.COMPLETED,
                InterviewSessionModel.ended_at >= after_date,
                InterviewSessionModel.is_deleted == False
            ))
            .order_by(desc(InterviewSessionModel.ended_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
