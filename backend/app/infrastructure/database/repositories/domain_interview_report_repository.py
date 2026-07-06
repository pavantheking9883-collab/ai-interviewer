"""InterviewReport Domain Repository Implementation"""
from uuid import UUID
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.interview_report import InterviewReport
from app.domain.repositories.interview_report_repository import IInterviewReportRepository
from app.infrastructure.database.models.report import ReportModel
from app.infrastructure.database.models.interview_session import InterviewSessionModel
from app.infrastructure.database.mappers.interview_report_mapper import InterviewReportMapper


class InterviewReportRepository(IInterviewReportRepository):
    def __init__(self, session: AsyncSession):
        self.session = session
        self.mapper = InterviewReportMapper()
    
    async def create(self, entity: InterviewReport) -> InterviewReport:
        model = self.mapper.to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> InterviewReport | None:
        stmt = select(ReportModel).where(and_(ReportModel.id == entity_id, ReportModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def update(self, entity: InterviewReport) -> InterviewReport:
        stmt = select(ReportModel).where(ReportModel.id == entity.id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ValueError(f"InterviewReport {entity.id} not found")
        self.mapper.update_model(entity, model)
        await self.session.flush()
        await self.session.refresh(model)
        return self.mapper.to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        stmt = select(ReportModel).where(and_(ReportModel.id == entity_id, ReportModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return False
        model.is_deleted = True
        await self.session.flush()
        return True
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[InterviewReport]:
        stmt = select(ReportModel).where(ReportModel.is_deleted == False).order_by(desc(ReportModel.generated_at)).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def count(self) -> int:
        stmt = select(ReportModel).where(ReportModel.is_deleted == False)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())
    
    async def get_by_session_id(self, session_id: UUID) -> InterviewReport | None:
        stmt = select(ReportModel).where(and_(ReportModel.session_id == session_id, ReportModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self.mapper.to_entity(model) if model else None
    
    async def get_by_user_id(self, user_id: UUID, skip: int = 0, limit: int = 100) -> list[InterviewReport]:
        stmt = (select(ReportModel).join(InterviewSessionModel, ReportModel.session_id == InterviewSessionModel.id)
                .where(and_(InterviewSessionModel.user_id == user_id, ReportModel.is_deleted == False))
                .order_by(desc(ReportModel.generated_at)).offset(skip).limit(limit))
        result = await self.session.execute(stmt)
        return [self.mapper.to_entity(m) for m in result.scalars().all()]
    
    async def exists_for_session(self, session_id: UUID) -> bool:
        report = await self.get_by_session_id(session_id)
        return report is not None
    
    async def delete_by_session_id(self, session_id: UUID) -> bool:
        stmt = select(ReportModel).where(and_(ReportModel.session_id == session_id, ReportModel.is_deleted == False))
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return False
        model.is_deleted = True
        await self.session.flush()
        return True
