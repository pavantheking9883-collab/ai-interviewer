"""
Scoring Service Implementation
"""

from uuid import UUID

from app.application.common.event_dispatcher import IEventDispatcher
from app.application.common.exceptions import (
    ConflictException,
    ForbiddenException,
    InvalidStateException,
    NotFoundException,
    map_domain_exception,
)
from app.application.common.unit_of_work import IUnitOfWork
from app.application.dtos.score_dtos import (
    BatchScoreRequest,
    BatchScoreResponse,
    ScoreBreakdownResponse,
    ScoreResponse,
    ScoreStatisticsResponse,
)
from app.application.services.interfaces.scoring_service import IScoringService
from app.domain.entities.answer_score import AnswerScore
from app.domain.value_objects.score import Score


class ScoringService(IScoringService):
    """
    Scoring service implementation.

    Multi-dimensional scoring on four axes (0-100 each):
        relevance   — how directly the answer addresses the question
        depth       — depth of knowledge / technical accuracy
        clarity     — communication quality and structure
        confidence  — tone, delivery, and conviction

    Overall score = weighted average of the four dimensions.
    Weights are configurable; defaults are equal (25% each).

    LLM is injected for feedback generation (stub in Phase 4).
    """

    # Default weights — must sum to 1.0
    DEFAULT_WEIGHTS = {
        "relevance":   0.30,
        "depth":       0.30,
        "clarity":     0.20,
        "confidence":  0.20,
    }

    def __init__(
        self,
        uow: IUnitOfWork,
        event_dispatcher: IEventDispatcher,
        llm_service=None,   # ILLMService — wired in Phase 5
        weights: dict[str, float] | None = None,
    ):
        self._uow = uow
        self._events = event_dispatcher
        self._llm = llm_service
        self._weights = weights or self.DEFAULT_WEIGHTS

    # ------------------------------------------------------------------ #
    # Score single answer
    # ------------------------------------------------------------------ #

    async def score_answer(
        self, answer_id: UUID, user_id: UUID, force_rescore: bool = False
    ) -> ScoreResponse:
        try:
            async with self._uow:
                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)

                # Ownership check
                await self._assert_answer_owner(answer, user_id)

                existing = await self._uow.answer_scores.find_by_answer(answer_id)
                if existing and not force_rescore:
                    raise ConflictException(
                        "Answer has already been scored. Use force_rescore=True to re-score."
                    )

                # Delete existing score if re-scoring
                if existing and force_rescore:
                    await self._uow.answer_scores.delete(existing.id)

                # Run scoring (LLM or stub)
                scores, feedback = await self._run_scorer(answer)

                overall = self._calculate_overall(scores)
                score_entity = AnswerScore.create(
                    answer_id=answer_id,
                    relevance_score=Score(value=scores["relevance"]),
                    depth_score=Score(value=scores["depth"]),
                    clarity_score=Score(value=scores["clarity"]),
                    confidence_score=Score(value=scores["confidence"]),
                    overall_score=Score(value=overall),
                    feedback=feedback,
                )
                await self._uow.answer_scores.add(score_entity)
                await self._uow.flush()

                # Mark the answer entity as scored
                answer.mark_scored()
                await self._uow.answers.update(answer)

                events = score_entity.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(score_entity)

        except (NotFoundException, ForbiddenException, ConflictException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Batch scoring
    # ------------------------------------------------------------------ #

    async def batch_score_answers(
        self, request: BatchScoreRequest, user_id: UUID
    ) -> BatchScoreResponse:
        scores: list[ScoreResponse] = []
        failed: list[dict[str, str]] = []

        for answer_id in request.answer_ids:
            try:
                score = await self.score_answer(answer_id, user_id)
                scores.append(score)
            except Exception as exc:
                failed.append(
                    {"answer_id": str(answer_id), "error": str(exc)}
                )

        return BatchScoreResponse(
            scores=scores,
            total_scored=len(scores),
            failed=failed,
        )

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #

    async def get_score(self, score_id: UUID, user_id: UUID) -> ScoreResponse:
        try:
            async with self._uow:
                score = await self._uow.answer_scores.get(score_id)
                if score is None:
                    raise NotFoundException("Score", score_id)
                await self._assert_score_owner(score, user_id)

            return self._to_response(score)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_score_by_answer(
        self, answer_id: UUID, user_id: UUID
    ) -> ScoreResponse:
        try:
            async with self._uow:
                score = await self._uow.answer_scores.find_by_answer(answer_id)
                if score is None:
                    raise NotFoundException("Score for answer", answer_id)
                await self._assert_score_owner(score, user_id)

            return self._to_response(score)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_score_breakdown(
        self, score_id: UUID, user_id: UUID
    ) -> ScoreBreakdownResponse:
        try:
            async with self._uow:
                score = await self._uow.answer_scores.get(score_id)
                if score is None:
                    raise NotFoundException("Score", score_id)
                await self._assert_score_owner(score, user_id)

            return ScoreBreakdownResponse(
                score_id=score.id,
                answer_id=score.answer_id,
                relevance={"score": score.relevance_score.value, "justification": ""},
                depth={"score": score.depth_score.value, "justification": ""},
                clarity={"score": score.clarity_score.value, "justification": ""},
                confidence={"score": score.confidence_score.value, "justification": ""},
                overall_score=score.overall_score.value,
                strengths=[],
                weaknesses=[],
                improvement_tips=[score.feedback] if score.feedback else [],
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Statistics
    # ------------------------------------------------------------------ #

    async def get_session_statistics(
        self, session_id: UUID, user_id: UUID
    ) -> ScoreStatisticsResponse:
        try:
            async with self._uow:
                session = await self._uow.interview_sessions.get(session_id)
                if session is None:
                    raise NotFoundException("InterviewSession", session_id)
                if session.user_id != user_id:
                    raise ForbiddenException(
                        "You do not have access to this interview session"
                    )

                scores = await self._uow.answer_scores.find_by_session(session_id)

            return self._build_statistics(
                entity_id=session_id,
                entity_type="session",
                scores=scores,
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_user_statistics(self, user_id: UUID) -> ScoreStatisticsResponse:
        try:
            async with self._uow:
                scores = await self._uow.answer_scores.find_by_user(user_id)

            return self._build_statistics(
                entity_id=user_id,
                entity_type="user",
                scores=scores,
            )

        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Admin operations
    # ------------------------------------------------------------------ #

    async def rescore_answer(
        self, answer_id: UUID, user_id: UUID
    ) -> ScoreResponse:
        return await self.score_answer(answer_id, user_id, force_rescore=True)

    async def delete_score(self, score_id: UUID, user_id: UUID) -> None:
        try:
            async with self._uow:
                score = await self._uow.answer_scores.get(score_id)
                if score is None:
                    raise NotFoundException("Score", score_id)
                await self._assert_score_owner(score, user_id)
                await self._uow.answer_scores.delete(score_id)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    async def _assert_answer_owner(self, answer, user_id: UUID) -> None:
        question = await self._uow.questions.get(answer.question_id)
        if question is None:
            raise NotFoundException("Question", answer.question_id)
        session = await self._uow.interview_sessions.get(question.session_id)
        if session is None or session.user_id != user_id:
            raise ForbiddenException("You do not have access to this answer")

    async def _assert_score_owner(self, score: AnswerScore, user_id: UUID) -> None:
        answer = await self._uow.answers.get(score.answer_id)
        if answer is not None:
            await self._assert_answer_owner(answer, user_id)

    async def _run_scorer(
        self, answer
    ) -> tuple[dict[str, int], str]:
        """
        Run the scorer. Uses LLM if available, otherwise returns stub scores.
        Returns: (dimension_scores, feedback_text)
        """
        if self._llm is not None:
            return await self._llm.score_answer(answer)

        # Phase 4 stub — neutral mid-range scores
        stub_scores = {
            "relevance":  70,
            "depth":      65,
            "clarity":    72,
            "confidence": 68,
        }
        stub_feedback = (
            "Stub feedback — LLM scoring will be active in Phase 5. "
            "Answer was processed and recorded successfully."
        )
        return stub_scores, stub_feedback

    def _calculate_overall(self, scores: dict[str, int]) -> int:
        """Weighted average of dimension scores, rounded to nearest integer."""
        total = sum(
            scores[dim] * weight
            for dim, weight in self._weights.items()
            if dim in scores
        )
        return round(total)

    @staticmethod
    def _build_statistics(
        entity_id: UUID,
        entity_type: str,
        scores: list[AnswerScore],
    ) -> ScoreStatisticsResponse:
        if not scores:
            return ScoreStatisticsResponse(
                entity_id=entity_id,
                entity_type=entity_type,
                total_scores=0,
                average_relevance=0.0,
                average_depth=0.0,
                average_clarity=0.0,
                average_confidence=0.0,
                average_overall=0.0,
                score_distribution={},
            )

        def avg(attr: str) -> float:
            return round(
                sum(getattr(s, attr).value for s in scores) / len(scores), 1
            )

        # Distribution buckets: 0-20, 21-40, 41-60, 61-80, 81-100
        distribution: dict[str, int] = {
            "0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0
        }
        for s in scores:
            v = s.overall_score.value
            if v <= 20:
                distribution["0-20"] += 1
            elif v <= 40:
                distribution["21-40"] += 1
            elif v <= 60:
                distribution["41-60"] += 1
            elif v <= 80:
                distribution["61-80"] += 1
            else:
                distribution["81-100"] += 1

        return ScoreStatisticsResponse(
            entity_id=entity_id,
            entity_type=entity_type,
            total_scores=len(scores),
            average_relevance=avg("relevance_score"),
            average_depth=avg("depth_score"),
            average_clarity=avg("clarity_score"),
            average_confidence=avg("confidence_score"),
            average_overall=avg("overall_score"),
            score_distribution=distribution,
        )

    @staticmethod
    def _to_response(score: AnswerScore) -> ScoreResponse:
        return ScoreResponse(
            id=score.id,
            answer_id=score.answer_id,
            relevance_score=score.relevance_score.value,
            depth_score=score.depth_score.value,
            clarity_score=score.clarity_score.value,
            confidence_score=score.confidence_score.value,
            overall_score=score.overall_score.value,
            feedback=score.feedback or "",
            scored_at=score.scored_at,
            created_at=score.created_at,
            updated_at=score.updated_at,
        )
