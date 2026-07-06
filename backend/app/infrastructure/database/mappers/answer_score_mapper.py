"""
AnswerScore Entity-ORM Mapper

ORM ScoreModel fields: answer_id, session_id, relevance, depth, clarity,
                       confidence_tone, overall, reasoning, scored_at
Domain AnswerScore entity uses a Score value object with a single value.
We map the ORM's `overall` field → Score.value and store feedback in `reasoning`.
"""
from datetime import datetime, timezone

from app.domain.entities.answer_score import AnswerScore
from app.domain.value_objects.score import Score, ScoreCategory
from app.infrastructure.database.models.score import ScoreModel


def _overall_to_100(value: float) -> float:
    """Convert 0-10 ORM score to 0-100 domain score."""
    return min(100.0, max(0.0, value * 10.0))


def _100_to_overall(value: float) -> float:
    """Convert 0-100 domain score to 0-10 ORM score."""
    return min(10.0, max(0.0, value / 10.0))


class AnswerScoreMapper:
    """Bidirectional mapper for AnswerScore entity ↔ ScoreModel."""

    @staticmethod
    def to_entity(model: ScoreModel) -> AnswerScore:
        """Convert ORM model → domain entity."""
        # Use the overall score as the primary domain Score value (0-100 scale)
        score = Score(
            value=_overall_to_100(model.overall),
            category=ScoreCategory.TECHNICAL_ACCURACY,
            max_value=100.0,
        )

        return AnswerScore(
            id=model.id,
            answer_id=model.answer_id,
            score=score,
            feedback=model.reasoning,
            created_at=model.created_at,
            updated_at=model.updated_at,
            version=model.version,
        )

    @staticmethod
    def to_model(entity: AnswerScore) -> ScoreModel:
        """Convert domain entity → ORM model."""
        overall_10 = _100_to_overall(entity.score.value)

        return ScoreModel(
            id=entity.id,
            answer_id=entity.answer_id,
            session_id=None,  # will be set by the caller who has session context
            relevance=overall_10,
            depth=overall_10,
            clarity=overall_10,
            confidence_tone=overall_10,
            overall=overall_10,
            reasoning=entity.feedback,
            scored_at=entity.created_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version,
        )

    @staticmethod
    def update_model(entity: AnswerScore, model: ScoreModel) -> None:
        """Update existing ORM model in-place."""
        overall_10 = _100_to_overall(entity.score.value)
        model.overall = overall_10
        model.relevance = overall_10
        model.depth = overall_10
        model.clarity = overall_10
        model.confidence_tone = overall_10
        model.reasoning = entity.feedback
        model.updated_at = entity.updated_at
        model.version = entity.version
