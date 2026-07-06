"""Answer Domain Repository Implementation"""
from uuid import UUID
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.answer import Answer
from app.domain.repositories.answer_repository import IAnswerRepository
from app.infrastructure.database.models.answer import AnswerModel
from app.infrastructure.database.mappers.answer_mapper import AnswerMapper


class AnswerRepository(IAnswerRepository):
    def __init__(self, session: AsyncSession):
        self.session = session
        self.mapper = AnswerMapper()
    
    async def create(self, entity: Answer) -> Answer:
        model = self.mapper.to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> Answer | None:
        stmt = select(AnswerModel).where(and_(AnswerModel.id == entity_id, AnswerModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def update(self, entity: Answer) -> Answer:
        stmt = select(AnswerModel).where(AnswerModel.id == entity.id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ValueError(f"Answer {entity.id} not found")
        self.mapper.update_model(entity, model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        stmt = select(AnswerModel).where(and_(AnswerModel.id == entity_id, AnswerModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return False
        model.is_deleted = True
        await self.session.flush()
        return True
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[Answer]:
        stmt = select(AnswerModel).where(AnswerModel.is_deleted == False).order_by(desc(AnswerModel.created_at)).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def count(self) -> int:
        stmt = select(AnswerModel).where(AnswerModel.is_deleted == False)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def get_by_session_id(self, session_id: UUID, skip: int = 0, limit: int = 100) -> list[Answer]:
        stmt = (select(AnswerModel).where(and_(AnswerModel.session_id == session_id, AnswerModel.is_deleted == False))
                .order_by(desc(AnswerModel.answered_at)).offset(skip).limit(limit))
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_by_question_id(self, question_id: UUID) -> Answer | None:
        stmt = select(AnswerModel).where(and_(AnswerModel.question_id == question_id, AnswerModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def count_by_session(self, session_id: UUID) -> int:
        stmt = select(AnswerModel).where(and_(AnswerModel.session_id == session_id, AnswerModel.is_deleted == False))
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def delete_by_session_id(self, session_id: UUID) -> int:
        stmt = select(AnswerModel).where(and_(AnswerModel.session_id == session_id, AnswerModel.is_deleted == False))
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        for model in models:
            model.is_deleted = True
        await self.session.flush()
        return len(models)
