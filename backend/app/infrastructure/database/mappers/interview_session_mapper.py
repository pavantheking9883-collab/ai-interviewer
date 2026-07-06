"""
InterviewSession Entity-ORM Mapper

ORM field names: user_id, resume_id, jd_id, interview_type (str), difficulty (str),
                 status (str), started_at, ended_at, duration_secs, session_metadata, config
Domain SessionStatus values: pending, in_progress, completed, failed, cancelled
ORM status values:           PENDING, ACTIVE, PAUSED, COMPLETING, COMPLETED, FAILED, ABANDONED
"""
from app.domain.entities.interview_session import InterviewSession
from app.domain.value_objects.interview_types import InterviewType, SessionStatus
from app.infrastructure.database.models.interview_session import InterviewSessionModel

# SessionStatus: domain → ORM
_STATUS_D2O: dict[str, str] = {
    "pending": "PENDING",
    "in_progress": "ACTIVE",
    "completed": "COMPLETED",
    "failed": "FAILED",
    "cancelled": "ABANDONED",
}
# SessionStatus: ORM → domain
_STATUS_O2D: dict[str, str] = {
    "PENDING": "pending",
    "ACTIVE": "in_progress",
    "PAUSED": "in_progress",
    "COMPLETING": "in_progress",
    "COMPLETED": "completed",
    "FAILED": "failed",
    "ABANDONED": "cancelled",
}
# InterviewType: domain → ORM (both already uppercase-like via .value)
_TYPE_D2O: dict[str, str] = {
    "technical": "TECHNICAL",
    "hr": "HR",
    "behavioral": "BEHAVIORAL",
}
_TYPE_O2D: dict[str, str] = {
    "HR": "hr",
    "TECHNICAL": "technical",
    "BEHAVIORAL": "behavioral",
    "MIXED": "technical",  # fallback
}


class InterviewSessionMapper:
    """Bidirectional mapper for InterviewSession entity ↔ InterviewSessionModel."""

    @staticmethod
    def to_entity(model: InterviewSessionModel) -> InterviewSession:
        """Convert ORM model → domain entity."""
        status_str = model.status if isinstance(model.status, str) else model.status.value
        type_str = model.interview_type if isinstance(model.interview_type, str) else model.interview_type.value

        domain_status = SessionStatus(_STATUS_O2D.get(status_str, "pending"))
        domain_type = InterviewType(_TYPE_O2D.get(type_str, "technical"))

        return InterviewSession(
            id=model.id,
            user_id=model.user_id,
            interview_type=domain_type,
            status=domain_status,
            resume_id=model.resume_id,
            job_description_id=model.jd_id,
            started_at=model.started_at,
            ended_at=model.ended_at,
            context=dict(model.session_metadata or {}),
            created_at=model.created_at,
            updated_at=model.updated_at,
            version=model.version,
        )

    @staticmethod
    def to_model(entity: InterviewSession) -> InterviewSessionModel:
        """Convert domain entity → ORM model."""
        orm_status = _STATUS_D2O.get(entity.status.value, "PENDING")
        orm_type = _TYPE_D2O.get(entity.interview_type.value, "TECHNICAL")

        duration_secs = None
        if entity.started_at and entity.ended_at:
            duration_secs = int((entity.ended_at - entity.started_at).total_seconds())

        return InterviewSessionModel(
            id=entity.id,
            user_id=entity.user_id,
            resume_id=entity.resume_id,
            jd_id=entity.job_description_id,
            interview_type=orm_type,
            difficulty="MEDIUM",          # default; domain entity doesn't store this yet
            status=orm_status,
            started_at=entity.started_at,
            ended_at=entity.ended_at,
            duration_secs=duration_secs,
            session_metadata=entity.context,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version,
        )

    @staticmethod
    def update_model(entity: InterviewSession, model: InterviewSessionModel) -> None:
        """Update existing ORM model in-place."""
        model.status = _STATUS_D2O.get(entity.status.value, "PENDING")
        model.interview_type = _TYPE_D2O.get(entity.interview_type.value, "TECHNICAL")
        model.resume_id = entity.resume_id
        model.jd_id = entity.job_description_id
        model.started_at = entity.started_at
        model.ended_at = entity.ended_at

        if entity.started_at and entity.ended_at:
            model.duration_secs = int((entity.ended_at - entity.started_at).total_seconds())

        model.session_metadata = entity.context
        model.updated_at = entity.updated_at
        model.version = entity.version
