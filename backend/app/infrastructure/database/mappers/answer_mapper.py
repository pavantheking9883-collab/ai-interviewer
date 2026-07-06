"""
Answer Entity-ORM Mapper

ORM field names: question_id, session_id, transcript_text, answered_at,
                 audio_url, duration_secs (float), stt_confidence
Domain fields:   answer_text, duration_seconds (int), transcription_confidence
"""
from app.domain.entities.answer import Answer
from app.infrastructure.database.models.answer import AnswerModel


class AnswerMapper:
    """Bidirectional mapper for Answer entity ↔ AnswerModel."""

    @staticmethod
    def to_entity(model: AnswerModel) -> Answer:
        """Convert ORM model → domain entity."""
        duration_seconds = None
        if model.duration_secs is not None:
            duration_seconds = int(model.duration_secs)

        return Answer(
            id=model.id,
            session_id=model.session_id,
            question_id=model.question_id,
            answer_text=model.transcript_text,
            audio_url=model.audio_url,
            transcription_confidence=model.stt_confidence,
            answered_at=model.answered_at,
            duration_seconds=duration_seconds,
            metadata={},
            created_at=model.created_at,
            updated_at=model.updated_at,
            version=model.version,
        )

    @staticmethod
    def to_model(entity: Answer) -> AnswerModel:
        """Convert domain entity → ORM model."""
        duration_secs = float(entity.duration_seconds) if entity.duration_seconds is not None else None

        return AnswerModel(
            id=entity.id,
            session_id=entity.session_id,
            question_id=entity.question_id,
            transcript_text=entity.answer_text,
            audio_url=entity.audio_url,
            stt_confidence=entity.transcription_confidence,
            answered_at=entity.answered_at,
            duration_secs=duration_secs,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version,
        )

    @staticmethod
    def update_model(entity: Answer, model: AnswerModel) -> None:
        """Update existing ORM model in-place."""
        model.transcript_text = entity.answer_text
        model.audio_url = entity.audio_url
        model.stt_confidence = entity.transcription_confidence
        model.duration_secs = float(entity.duration_seconds) if entity.duration_seconds is not None else None
        model.updated_at = entity.updated_at
        model.version = entity.version
