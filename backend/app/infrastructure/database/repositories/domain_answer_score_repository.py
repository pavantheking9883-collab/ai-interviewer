"""AnswerScore Domain Repository Implementation"""
from uuid import UUID
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.answer_score import AnswerScore
from app.domain.repositories.answer_score_repository import IAnswerScoreRepository
from app.infrastructure.database.models.score import ScoreModel
from app.infrastructure.database.mappers.answer_score_mapper import AnswerScoreMapper


class AnswerScoreRepository(IAnswerScoreRepository):
    def __init__(self, session: AsyncSession):
        self.session = session
        self.mapper = AnswerScoreMapper()
    
    async def create(self, entity: AnswerScore) -> AnswerScore:
        model = self.mapper.to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> AnswerScore | None:
        stmt = select(ScoreModel).where(and_(ScoreModel.id == entity_id, ScoreModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def update(self, entity: AnswerScore) -> AnswerScore:
        stmt = select(ScoreModel).where(ScoreModel.id == entity.id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ValueError(f"AnswerScore {entity.id} not found")
        self.mapper.update_model(entity, model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        stmt = select(ScoreModel).where(and_(ScoreModel.id == entity_id, ScoreModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return False
        model.is_deleted = True
        await self.session.flush()
        return True
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[AnswerScore]:
        stmt = select(ScoreModel).where(ScoreModel.is_deleted == False).order_by(desc(ScoreModel.created_at)).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def count(self) -> int:
        stmt = select(ScoreModel).where(ScoreModel.is_deleted == False)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def get_by_answer_id(self, answer_id: UUID) -> list[AnswerScore]:
        stmt = select(ScoreModel).where(and_(ScoreModel.answer_id == answer_id, ScoreModel.is_deleted == False)).order_by(desc(ScoreModel.created_at))
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def get_by_answer_and_category(self, answer_id: UUID, category: str) -> AnswerScore | None:
        stmt = select(ScoreModel).where(and_(ScoreModel.answer_id == answer_id, ScoreModel.category == category, ScoreModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def delete_by_answer_id(self, answer_id: UUID) -> int:
        stmt = select(ScoreModel).where(and_(ScoreModel.answer_id == answer_id, ScoreModel.is_deleted == False))
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        for model in models:
            model.is_deleted = True
        await self.session.flush()
        return len(models)
