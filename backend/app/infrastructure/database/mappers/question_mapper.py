"""
Question Entity-ORM Mapper

ORM field names: session_id, sequence_no, question_text, question_type (str ENUM),
                 topic, source, generated_at
Domain QuestionType values: technical, behavioral, situational, background
ORM question_type values:   OPENING, TECHNICAL, BEHAVIORAL, FOLLOW_UP, CLARIFICATION, STRESS, CLOSING
"""
from datetime import datetime, timezone

from app.domain.entities.question import Question
from app.domain.value_objects.interview_types import QuestionType, DifficultyLevel
from app.infrastructure.database.models.question import QuestionModel

_QTYPE_D2O: dict[str, str] = {
    "technical": "TECHNICAL",
    "behavioral": "BEHAVIORAL",
    "situational": "BEHAVIORAL",   # closest match
    "background": "OPENING",
}
_QTYPE_O2D: dict[str, str] = {
    "OPENING": "background",
    "TECHNICAL": "technical",
    "BEHAVIORAL": "behavioral",
    "FOLLOW_UP": "technical",
    "CLARIFICATION": "technical",
    "STRESS": "behavioral",
    "CLOSING": "background",
}


class QuestionMapper:
    """Bidirectional mapper for Question entity ↔ QuestionModel."""

    @staticmethod
    def to_entity(model: QuestionModel) -> Question:
        """Convert ORM model → domain entity."""
        qtype_str = model.question_type if isinstance(model.question_type, str) else model.question_type.value
        domain_type = QuestionType(_QTYPE_O2D.get(qtype_str, "technical"))

        return Question(
            id=model.id,
            session_id=model.session_id,
            question_text=model.question_text,
            question_type=domain_type,
            sequence_number=model.sequence_no,
            difficulty_level=None,  # not stored on ORM model
            asked_at=model.generated_at,
            context={"topic": model.topic, "source": model.source} if model.topic or model.source else {},
            created_at=model.created_at,
            updated_at=model.updated_at,
            version=model.version,
        )

    @staticmethod
    def to_model(entity: Question) -> QuestionModel:
        """Convert domain entity → ORM model."""
        orm_type = _QTYPE_D2O.get(entity.question_type.value, "TECHNICAL")
        topic = entity.context.get("topic")

        return QuestionModel(
            id=entity.id,
            session_id=entity.session_id,
            sequence_no=entity.sequence_number,
            question_text=entity.question_text,
            question_type=orm_type,
            topic=topic,
            source=entity.context.get("source", "AI"),
            generated_at=entity.asked_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version,
        )

    @staticmethod
    def update_model(entity: Question, model: QuestionModel) -> None:
        """Update existing ORM model in-place."""
        model.question_text = entity.question_text
        model.question_type = _QTYPE_D2O.get(entity.question_type.value, "TECHNICAL")
        model.sequence_no = entity.sequence_number
        model.topic = entity.context.get("topic")
        model.updated_at = entity.updated_at
        model.version = entity.version
