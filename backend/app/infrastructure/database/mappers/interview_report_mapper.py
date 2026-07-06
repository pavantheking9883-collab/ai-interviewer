"""
InterviewReport Entity-ORM Mapper

ORM ReportModel fields: session_id, user_id, overall_score (0-10), summary,
                        strengths (list), weaknesses (list), improvement_plan (list),
                        raw_analysis (dict), generated_at
Domain InterviewReport: session_id, overall_score (Score VO, 0-100),
                        strengths (list[str]), areas_for_improvement (list[str]),
                        detailed_feedback (dict), recommendations (dict)
"""
from app.domain.entities.interview_report import InterviewReport
from app.domain.value_objects.score import Score
from app.infrastructure.database.models.report import ReportModel


def _score_10_to_100(v: float) -> float:
    return min(100.0, max(0.0, v * 10.0))


def _score_100_to_10(v: float) -> float:
    return min(10.0, max(0.0, v / 10.0))


class InterviewReportMapper:
    """Bidirectional mapper for InterviewReport entity ↔ ReportModel."""

    @staticmethod
    def to_entity(model: ReportModel) -> InterviewReport:
        """Convert ORM model → domain entity."""
        overall_score = Score(value=_score_10_to_100(model.overall_score), max_value=100.0)

        # Map weaknesses → areas_for_improvement
        # Map improvement_plan + summary → detailed_feedback
        # Map raw_analysis → recommendations
        return InterviewReport(
            id=model.id,
            session_id=model.session_id,
            overall_score=overall_score,
            strengths=list(model.strengths or []),
            areas_for_improvement=list(model.weaknesses or []),
            detailed_feedback={
                "summary": model.summary,
                "improvement_plan": model.improvement_plan or [],
            },
            recommendations=dict(model.raw_analysis or {}),
            generated_at=model.generated_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
            version=model.version,
        )

    @staticmethod
    def to_model(entity: InterviewReport, user_id=None) -> ReportModel:
        """Convert domain entity → ORM model.

        Args:
            entity: InterviewReport domain entity
            user_id: Required FK; pass the session's user_id
        """
        from uuid import UUID
        summary = entity.detailed_feedback.get("summary", "")
        improvement_plan = entity.detailed_feedback.get("improvement_plan", [])

        return ReportModel(
            id=entity.id,
            session_id=entity.session_id,
            user_id=user_id,  # caller must supply
            overall_score=_score_100_to_10(entity.overall_score.value),
            summary=summary if isinstance(summary, str) else str(summary),
            strengths=entity.strengths,
            weaknesses=entity.areas_for_improvement,
            improvement_plan=improvement_plan if isinstance(improvement_plan, list) else [],
            raw_analysis=entity.recommendations,
            generated_at=entity.generated_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version,
        )

    @staticmethod
    def update_model(entity: InterviewReport, model: ReportModel) -> None:
        """Update existing ORM model in-place."""
        summary = entity.detailed_feedback.get("summary", "")
        improvement_plan = entity.detailed_feedback.get("improvement_plan", [])

        model.overall_score = _score_100_to_10(entity.overall_score.value)
        model.summary = summary if isinstance(summary, str) else str(summary)
        model.strengths = entity.strengths
        model.weaknesses = entity.areas_for_improvement
        model.improvement_plan = improvement_plan if isinstance(improvement_plan, list) else []
        model.raw_analysis = entity.recommendations
        model.updated_at = entity.updated_at
        model.version = entity.version
