"""
Report Generation Service Implementation
"""

from datetime import datetime, timezone
from uuid import UUID

from app.application.common.event_dispatcher import IEventDispatcher
from app.application.common.exceptions import (
    ConflictException,
    ForbiddenException,
    InvalidStateException,
    NotFoundException,
    ValidationException,
    map_domain_exception,
)
from app.application.common.unit_of_work import IUnitOfWork
from app.application.dtos.common import PaginationRequest
from app.application.dtos.report_dtos import (
    CompareReportsRequest,
    CompareReportsResponse,
    DetailedReportResponse,
    ExportReportResponse,
    GenerateReportRequest,
    ReportListResponse,
    ReportResponse,
    ReportSummaryResponse,
)
from app.application.services.interfaces.report_service import IReportService
from app.domain.entities.interview_report import InterviewReport
from app.domain.value_objects.score import Score


_ALLOWED_EXPORT_FORMATS = {"pdf", "json", "markdown"}


class ReportService(IReportService):
    """
    Report generation service implementation.

    Compiles a complete interview report from session data:
    - Aggregates all question/answer/score pairs
    - Calculates dimension averages
    - Uses LLM to generate narrative feedback (stub in Phase 4)
    - Stores report entity for future retrieval and comparison
    """

    def __init__(
        self,
        uow: IUnitOfWork,
        event_dispatcher: IEventDispatcher,
        llm_service=None,    # ILLMService — wired in Phase 5
        storage_service=None,  # IFileStorageService — for export
    ):
        self._uow = uow
        self._events = event_dispatcher
        self._llm = llm_service
        self._storage = storage_service

    # ------------------------------------------------------------------ #
    # Generation
    # ------------------------------------------------------------------ #

    async def generate_report(
        self, user_id: UUID, request: GenerateReportRequest
    ) -> ReportResponse:
        """Generate a comprehensive report for a completed interview session."""
        try:
            async with self._uow:
                session = await self._uow.interview_sessions.get(request.session_id)
                if session is None:
                    raise NotFoundException("InterviewSession", request.session_id)
                if session.user_id != user_id:
                    raise ForbiddenException(
                        "You do not have access to this interview session"
                    )
                if session.status.value != "completed":
                    raise InvalidStateException(
                        "Reports can only be generated for completed interviews",
                        current_state=session.status.value,
                    )

                # Check for existing report
                existing = await self._uow.interview_reports.find_by_session(
                    request.session_id
                )
                if existing:
                    raise ConflictException(
                        "A report already exists for this session. "
                        "Use regenerate_report to replace it."
                    )

                # Gather all scores
                scores = await self._uow.answer_scores.find_by_session(request.session_id)
                questions = await self._uow.questions.find_by_session(
                    session_id=request.session_id, skip=0, limit=1000
                )

                # Compute aggregate scores
                agg = self._aggregate_scores(scores)

                # Generate narrative via LLM or stub
                narrative = await self._generate_narrative(
                    session=session,
                    questions=questions,
                    scores=scores,
                    aggregate=agg,
                )

                report = InterviewReport.create(
                    session_id=request.session_id,
                    user_id=user_id,
                    overall_score=Score(value=agg["overall"]),
                    strengths=narrative["strengths"],
                    areas_for_improvement=narrative["areas_for_improvement"],
                    detailed_feedback=narrative["detailed_feedback"],
                    recommendations=narrative["recommendations"],
                    raw_analysis={"aggregate_scores": agg, "question_count": len(questions)},
                )

                await self._uow.interview_reports.add(report)
                await self._uow.flush()
                events = report.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(report)

        except (NotFoundException, ForbiddenException, ConflictException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def regenerate_report(
        self, session_id: UUID, user_id: UUID
    ) -> ReportResponse:
        """Delete existing report and regenerate."""
        try:
            async with self._uow:
                existing = await self._uow.interview_reports.find_by_session(session_id)
                if existing:
                    await self._uow.interview_reports.delete(existing.id)

            return await self.generate_report(
                user_id,
                GenerateReportRequest(
                    session_id=session_id, include_detailed_analysis=True
                ),
            )

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #

    async def get_report(self, report_id: UUID, user_id: UUID) -> ReportResponse:
        async with self._uow:
            report = await self._get_owned_report(report_id, user_id)
        return self._to_response(report)

    async def get_detailed_report(
        self, report_id: UUID, user_id: UUID
    ) -> DetailedReportResponse:
        try:
            async with self._uow:
                report = await self._get_owned_report(report_id, user_id)

                # Enrich with Q&A breakdown
                questions = await self._uow.questions.find_by_session(
                    session_id=report.session_id, skip=0, limit=1000
                )
                qa_pairs = []
                for q in questions:
                    answers = await self._uow.answers.find_by_question(q.id)
                    a = answers[0] if answers else None
                    score = (
                        await self._uow.answer_scores.find_by_answer(a.id)
                        if a
                        else None
                    )
                    qa_pairs.append(
                        {
                            "question": q.question_text,
                            "question_type": q.question_type.value,
                            "answer": a.answer_text if a else None,
                            "duration_seconds": a.duration.seconds if a else None,
                            "overall_score": score.overall_score.value if score else None,
                        }
                    )

                raw = report.raw_analysis or {}

            return DetailedReportResponse(
                report=self._to_response(report),
                performance_by_category=raw.get("aggregate_scores", {}),
                question_answers=qa_pairs,
                time_analysis={
                    "total_questions": len(questions),
                    "questions_answered": sum(1 for p in qa_pairs if p["answer"]),
                },
                topics_covered=raw.get("topics_covered", []),
                topics_to_review=raw.get("topics_to_review", []),
                benchmark_comparison=None,
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_report_by_session(
        self, session_id: UUID, user_id: UUID
    ) -> ReportResponse:
        try:
            async with self._uow:
                report = await self._uow.interview_reports.find_by_session(session_id)
                if report is None:
                    raise NotFoundException("Report for session", session_id)
                if report.user_id != user_id:
                    raise ForbiddenException("You do not have access to this report")

            return self._to_response(report)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def list_user_reports(
        self, user_id: UUID, pagination: PaginationRequest
    ) -> ReportListResponse:
        try:
            async with self._uow:
                reports = await self._uow.interview_reports.find_by_user(
                    user_id=user_id,
                    skip=pagination.skip,
                    limit=pagination.limit,
                )
                total = await self._uow.interview_reports.count_by_user(user_id)

            return ReportListResponse(
                reports=[self._to_response(r) for r in reports],
                total=total,
            )

        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_report_summary(self, user_id: UUID) -> ReportSummaryResponse:
        try:
            async with self._uow:
                reports = await self._uow.interview_reports.find_by_user(
                    user_id=user_id, skip=0, limit=10_000
                )

            if not reports:
                return ReportSummaryResponse(
                    user_id=user_id,
                    total_reports=0,
                    average_overall_score=0.0,
                    latest_report_id=None,
                    latest_report_date=None,
                    score_trend=[],
                    top_strengths=[],
                    top_improvement_areas=[],
                )

            scores = [r.overall_score.value for r in reports]
            avg_score = round(sum(scores) / len(scores), 1)

            sorted_reports = sorted(reports, key=lambda r: r.generated_at)
            trend = [
                {"date": r.generated_at.date().isoformat(), "score": r.overall_score.value}
                for r in sorted_reports
            ]

            # Aggregate strengths and improvements across all reports
            all_strengths: dict[str, int] = {}
            all_improvements: dict[str, int] = {}
            for r in reports:
                for s in r.strengths:
                    all_strengths[s] = all_strengths.get(s, 0) + 1
                for i in r.areas_for_improvement:
                    all_improvements[i] = all_improvements.get(i, 0) + 1

            top_strengths = sorted(
                all_strengths, key=all_strengths.get, reverse=True
            )[:5]
            top_improvements = sorted(
                all_improvements, key=all_improvements.get, reverse=True
            )[:5]

            latest = sorted_reports[-1]
            return ReportSummaryResponse(
                user_id=user_id,
                total_reports=len(reports),
                average_overall_score=avg_score,
                latest_report_id=latest.id,
                latest_report_date=latest.generated_at,
                score_trend=trend,
                top_strengths=top_strengths,
                top_improvement_areas=top_improvements,
            )

        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Compare
    # ------------------------------------------------------------------ #

    async def compare_reports(
        self, user_id: UUID, request: CompareReportsRequest
    ) -> CompareReportsResponse:
        try:
            async with self._uow:
                reports: list[InterviewReport] = []
                for rid in request.report_ids:
                    r = await self._get_owned_report(rid, user_id)
                    reports.append(r)

            # Build comparison
            dim_keys = ["relevance", "depth", "clarity", "confidence"]
            score_comparison: dict[str, list[float]] = {
                k: [] for k in dim_keys + ["overall"]
            }
            for r in reports:
                raw = r.raw_analysis or {}
                agg = raw.get("aggregate_scores", {})
                for k in dim_keys:
                    score_comparison[k].append(agg.get(k, 0.0))
                score_comparison["overall"].append(float(r.overall_score.value))

            # Recurring patterns
            strength_sets = [set(r.strengths) for r in reports]
            consistent_strengths = list(set.intersection(*strength_sets)) if strength_sets else []

            improvement_sets = [set(r.areas_for_improvement) for r in reports]
            persistent_weaknesses = (
                list(set.intersection(*improvement_sets)) if improvement_sets else []
            )

            return CompareReportsResponse(
                reports=[self._to_response(r) for r in reports],
                score_comparison=score_comparison,
                improvement_over_time={
                    "first_score": reports[0].overall_score.value if reports else 0,
                    "last_score": reports[-1].overall_score.value if reports else 0,
                    "delta": (
                        reports[-1].overall_score.value - reports[0].overall_score.value
                    ) if len(reports) >= 2 else 0,
                },
                consistent_strengths=consistent_strengths,
                persistent_weaknesses=persistent_weaknesses,
                recommendations=[
                    f"Focus on improving: {', '.join(persistent_weaknesses[:3])}"
                ] if persistent_weaknesses else [],
            )

        except (NotFoundException, ForbiddenException, ValidationException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Export
    # ------------------------------------------------------------------ #

    async def export_report(
        self, report_id: UUID, user_id: UUID, format: str = "pdf"
    ) -> ExportReportResponse:
        try:
            if format not in _ALLOWED_EXPORT_FORMATS:
                raise ValidationException(
                    f"Invalid format. Allowed: {_ALLOWED_EXPORT_FORMATS}",
                    field="format",
                )

            async with self._uow:
                report = await self._get_owned_report(report_id, user_id)

            # Phase 5 will implement actual file generation
            download_url = f"/api/v1/reports/{report_id}/download?format={format}"
            from datetime import timedelta
            expires = datetime.now(tz=timezone.utc) + timedelta(hours=1)

            return ExportReportResponse(
                report_id=report_id,
                download_url=download_url,
                format=format,
                expires_at=expires,
            )

        except (NotFoundException, ForbiddenException, ValidationException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Delete
    # ------------------------------------------------------------------ #

    async def delete_report(self, report_id: UUID, user_id: UUID) -> None:
        try:
            async with self._uow:
                report = await self._get_owned_report(report_id, user_id)
                await self._uow.interview_reports.delete(report.id)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    async def _get_owned_report(
        self, report_id: UUID, user_id: UUID
    ) -> InterviewReport:
        report = await self._uow.interview_reports.get(report_id)
        if report is None:
            raise NotFoundException("Report", report_id)
        if report.user_id != user_id:
            raise ForbiddenException("You do not have access to this report")
        return report

    @staticmethod
    def _aggregate_scores(scores: list) -> dict[str, float]:
        """Calculate per-dimension averages across all answer scores."""
        if not scores:
            return {
                "relevance": 0.0, "depth": 0.0,
                "clarity": 0.0, "confidence": 0.0, "overall": 0.0,
            }

        def avg(attr: str) -> float:
            return round(
                sum(getattr(s, attr).value for s in scores) / len(scores), 1
            )

        return {
            "relevance":  avg("relevance_score"),
            "depth":      avg("depth_score"),
            "clarity":    avg("clarity_score"),
            "confidence": avg("confidence_score"),
            "overall":    avg("overall_score"),
        }

    async def _generate_narrative(
        self, session, questions, scores, aggregate: dict
    ) -> dict:
        """Generate narrative feedback via LLM or stub."""
        if self._llm is not None:
            return await self._llm.generate_report_narrative(
                session=session,
                questions=questions,
                scores=scores,
                aggregate=aggregate,
            )

        # Phase 4 stub
        overall = aggregate.get("overall", 0)
        return {
            "strengths": [
                "Demonstrated clear communication",
                "Provided structured responses",
            ],
            "areas_for_improvement": [
                "Could improve technical depth",
                "More concrete examples would strengthen answers",
            ],
            "detailed_feedback": (
                f"Overall performance score: {overall}/100. "
                "This is a stub report generated before LLM integration. "
                "Full AI-powered feedback will be available in Phase 5."
            ),
            "recommendations": [
                "Review fundamental concepts related to the interview topics",
                "Practice STAR method for behavioral questions",
                "Work on providing more specific examples",
            ],
        }

    @staticmethod
    def _to_response(report: InterviewReport) -> ReportResponse:
        return ReportResponse(
            id=report.id,
            session_id=report.session_id,
            user_id=report.user_id,
            overall_score=report.overall_score.value,
            strengths=report.strengths,
            areas_for_improvement=report.areas_for_improvement,
            detailed_feedback=report.detailed_feedback,
            recommendations=report.recommendations,
            generated_at=report.generated_at,
            created_at=report.created_at,
            updated_at=report.updated_at,
        )
