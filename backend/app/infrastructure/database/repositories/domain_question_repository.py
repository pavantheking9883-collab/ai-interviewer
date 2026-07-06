"""Question Domain Repository Implementation"""
from uuid import UUID
from sqlalchemy import select, and_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.question import Question
from app.domain.repositories.question_repository import IQuestionRepository
from app.infrastructure.database.models.question import QuestionModel
from app.infrastructure.database.mappers.question_mapper import QuestionMapper


class QuestionRepository(IQuestionRepository):
    def __init__(self, session: AsyncSession):
        self.session = session
        self.mapper = QuestionMapper()
    
    async def create(self, entity: Question) -> Question:
        model = self.mapper.to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> Question | None:
        stmt = select(QuestionModel).where(and_(QuestionModel.id == entity_id, QuestionModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def update(self, entity: Question) -> Question:
        stmt = select(QuestionModel).where(QuestionModel.id == entity.id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ValueError(f"Question {entity.id} not found")
        self.mapper.update_model(entity, model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        stmt = select(QuestionModel).where(and_(QuestionModel.id == entity_id, QuestionModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return False
        model.is_deleted = True
        await self.session.flush()
        return True
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[Question]:
        stmt = select(QuestionModel).where(QuestionModel.is_deleted == False).order_by(desc(QuestionModel.created_at)).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def count(self) -> int:
        stmt = select(QuestionModel).where(QuestionModel.is_deleted == False)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def get_by_session_id(self, session_id: UUID, skip: int = 0, limit: int = 100) -> list[Question]:
        stmt = (select(QuestionModel).where(and_(QuestionModel.session_id == session_id, QuestionModel.is_deleted == False))
                .order_by(asc(QuestionModel.sequence_number)).offset(skip).limit(limit))
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_by_session_ordered(self, session_id: UUID) -> list[Question]:
        return await self.get_by_session_id(session_id, skip=0, limit=1000)
    
    async def count_by_session(self, session_id: UUID) -> int:
        stmt = select(QuestionModel).where(and_(QuestionModel.session_id == session_id, QuestionModel.is_deleted == False))
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def delete_by_session_id(self, session_id: UUID) -> int:
        stmt = select(QuestionModel).where(and_(QuestionModel.session_id == session_id, QuestionModel.is_deleted == False))
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        for model in models:
            model.is_deleted = True
        await self.session.flush()
        return len(models)
