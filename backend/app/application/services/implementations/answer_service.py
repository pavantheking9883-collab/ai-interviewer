"""
Answer Processing Service Implementation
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
from app.application.dtos.answer_dtos import (
    AnswerAnalysisResponse,
    AnswerListResponse,
    AnswerResponse,
    SubmitAnswerRequest,
)
from app.application.dtos.common import PaginationRequest
from app.application.services.interfaces.answer_service import IAnswerService
from app.domain.entities.answer import Answer
from app.domain.value_objects.duration import Duration


class AnswerService(IAnswerService):
    """
    Answer processing service implementation.

    Handles answer submission, storage, transcription corrections,
    and coordination with the scoring pipeline.
    """

    def __init__(
        self,
        uow: IUnitOfWork,
        event_dispatcher: IEventDispatcher,
        scoring_service=None,   # IScoringService — injected to avoid circular dep
    ):
        self._uow = uow
        self._events = event_dispatcher
        self._scoring = scoring_service  # optionally injected after construction

    # ------------------------------------------------------------------ #
    # Submission
    # ------------------------------------------------------------------ #

    async def submit_answer(
        self, user_id: UUID, request: SubmitAnswerRequest
    ) -> AnswerResponse:
        """Accept an answer for a question, persist it, and trigger scoring."""
        try:
            async with self._uow:
                question = await self._uow.questions.get(request.question_id)
                if question is None:
                    raise NotFoundException("Question", request.question_id)

                # Verify ownership through session
                session = await self._uow.interview_sessions.get(question.session_id)
                if session is None or session.user_id != user_id:
                    raise ForbiddenException("You do not have access to this question")

                if session.status.value not in {"in_progress", "paused", "completing"}:
                    raise InvalidStateException(
                        "Cannot submit answers to a session that is not active",
                        current_state=session.status.value,
                    )

                # One answer per question
                existing = await self._uow.answers.find_by_question(question.id)
                if existing:
                    raise ConflictException(
                        "A answer has already been submitted for this question"
                    )

                answer = Answer.create(
                    question_id=question.id,
                    session_id=session.id,
                    answer_text=request.answer_text,
                    audio_url=request.audio_url,
                    duration=Duration(seconds=request.duration_seconds),
                    transcription_confidence=request.transcription_confidence,
                    metadata=request.metadata or {},
                )
                await self._uow.answers.add(answer)
                await self._uow.flush()

                # Keep session answer count in sync
                session.increment_answer_count()
                await self._uow.interview_sessions.update(session)

                events = answer.collect_events()

            await self._events.dispatch_many(events)

            # Async scoring: fire-and-forget via event dispatcher
            # The ScoringService listens for AnswerSubmitted events
            return self._to_response(answer, session_id=session.id)

        except (NotFoundException, ForbiddenException, ConflictException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #

    async def get_answer(self, answer_id: UUID, user_id: UUID) -> AnswerResponse:
        try:
            async with self._uow:
                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)
                session_id = await self._get_session_id_for_answer(answer, user_id)

            return self._to_response(answer, session_id=session_id)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def list_session_answers(
        self,
        session_id: UUID,
        user_id: UUID,
        pagination: PaginationRequest,
    ) -> AnswerListResponse:
        try:
            async with self._uow:
                session = await self._uow.interview_sessions.get(session_id)
                if session is None:
                    raise NotFoundException("InterviewSession", session_id)
                if session.user_id != user_id:
                    raise ForbiddenException(
                        "You do not have access to this interview session"
                    )

                answers = await self._uow.answers.find_by_session(
                    session_id=session_id,
                    skip=pagination.skip,
                    limit=pagination.limit,
                )
                total = await self._uow.answers.count_by_session(session_id)

            return AnswerListResponse(
                answers=[self._to_response(a, session_id=session_id) for a in answers],
                total=total,
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def list_question_answers(
        self, question_id: UUID, user_id: UUID
    ) -> AnswerListResponse:
        try:
            async with self._uow:
                question = await self._uow.questions.get(question_id)
                if question is None:
                    raise NotFoundException("Question", question_id)

                session = await self._uow.interview_sessions.get(question.session_id)
                if session is None or session.user_id != user_id:
                    raise ForbiddenException("You do not have access to this question")

                answers = await self._uow.answers.find_by_question(question_id)

            return AnswerListResponse(
                answers=[
                    self._to_response(a, session_id=question.session_id)
                    for a in answers
                ],
                total=len(answers),
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Analysis
    # ------------------------------------------------------------------ #

    async def analyze_answer(
        self, answer_id: UUID, user_id: UUID
    ) -> AnswerAnalysisResponse:
        """Lightweight analysis: key-point extraction (LLM stub for Phase 4)."""
        try:
            async with self._uow:
                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)
                await self._get_session_id_for_answer(answer, user_id)

            # Phase 5 will replace this stub with an actual LLM call
            return AnswerAnalysisResponse(
                answer_id=answer.id,
                key_points_identified=[],
                missing_points=[],
                technical_accuracy=None,
                communication_quality=None,
                suggestions=["Complete LLM integration in Phase 5"],
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Trigger scoring
    # ------------------------------------------------------------------ #

    async def trigger_scoring(self, answer_id: UUID, user_id: UUID) -> None:
        """Explicitly trigger scoring for an answer."""
        try:
            async with self._uow:
                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)
                await self._get_session_id_for_answer(answer, user_id)

                existing_score = await self._uow.answer_scores.find_by_answer(answer_id)
                if existing_score:
                    raise ConflictException("This answer has already been scored")

            if self._scoring is not None:
                await self._scoring.score_answer(answer_id, user_id)

        except (NotFoundException, ForbiddenException, ConflictException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Update transcription
    # ------------------------------------------------------------------ #

    async def update_transcription(
        self, answer_id: UUID, user_id: UUID, corrected_text: str
    ) -> AnswerResponse:
        try:
            async with self._uow:
                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)
                session_id = await self._get_session_id_for_answer(answer, user_id)

                existing_score = await self._uow.answer_scores.find_by_answer(answer_id)
                if existing_score:
                    raise InvalidStateException(
                        "Cannot update transcription after answer has been scored",
                        current_state="scored",
                    )

                answer.update_transcription(corrected_text)
                await self._uow.answers.update(answer)

            return self._to_response(answer, session_id=session_id)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Delete
    # ------------------------------------------------------------------ #

    async def delete_answer(self, answer_id: UUID, user_id: UUID) -> None:
        try:
            async with self._uow:
                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)
                await self._get_session_id_for_answer(answer, user_id)

                existing_score = await self._uow.answer_scores.find_by_answer(answer_id)
                if existing_score:
                    raise InvalidStateException(
                        "Cannot delete answer after it has been scored",
                        current_state="scored",
                    )

                await self._uow.answers.delete(answer_id)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    async def _get_session_id_for_answer(
        self, answer: Answer, user_id: UUID
    ) -> UUID:
        """Resolve the session for an answer and verify ownership."""
        question = await self._uow.questions.get(answer.question_id)
        if question is None:
            raise NotFoundException("Question", answer.question_id)

        session = await self._uow.interview_sessions.get(question.session_id)
        if session is None or session.user_id != user_id:
            raise ForbiddenException("You do not have access to this answer")

        return session.id

    @staticmethod
    def _to_response(answer: Answer, session_id: UUID) -> AnswerResponse:
        return AnswerResponse(
            id=answer.id,
            question_id=answer.question_id,
            session_id=session_id,
            answer_text=answer.answer_text,
            audio_url=answer.audio_url,
            duration_seconds=answer.duration.seconds,
            transcription_confidence=answer.transcription_confidence,
            answered_at=answer.answered_at,
            is_scored=answer.is_scored,
            created_at=answer.created_at,
            updated_at=answer.updated_at,
        )
