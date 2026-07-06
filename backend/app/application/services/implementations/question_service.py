"""
Question Generation Service Implementation
"""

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
from app.application.dtos.question_dtos import (
    QuestionContextResponse,
    QuestionListResponse,
    QuestionResponse,
)
from app.application.services.interfaces.question_service import IQuestionService
from app.domain.entities.interview_session import InterviewSession
from app.domain.entities.question import Question
from app.domain.value_objects.interview_types import DifficultyLevel, QuestionType


_ACTIVE_STATUSES = {"in_progress", "paused", "completing"}


class QuestionService(IQuestionService):
    """
    Question generation service implementation.

    Generates questions adaptively based on:
    - Interview type (technical / hr / behavioral)
    - Interview context (topics covered, difficulty progression)
    - Previous answers (for follow-up / clarification questions)
    - LLM abstraction layer (injected via ILLMService — not wired yet, uses stub)
    """

    # Maximum questions per session before forcing a closing question
    MAX_QUESTIONS = 15

    def __init__(
        self,
        uow: IUnitOfWork,
        event_dispatcher: IEventDispatcher,
        llm_service=None,   # ILLMService — injected once Phase 5 is wired
    ):
        self._uow = uow
        self._events = event_dispatcher
        self._llm = llm_service  # may be None during Phase 4

    # ------------------------------------------------------------------ #
    # Generation
    # ------------------------------------------------------------------ #

    async def generate_opening_question(
        self, session_id: UUID, user_id: UUID
    ) -> QuestionResponse:
        """Generate the first question of an interview."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                self._assert_active(session)

                existing = await self._uow.questions.find_by_session(
                    session_id=session_id, skip=0, limit=1
                )
                if existing:
                    raise ConflictException(
                        "Opening question already exists for this session"
                    )

                question = await self._build_question(
                    session=session,
                    q_type=QuestionType.OPENING,
                    sequence_number=1,
                )
                await self._uow.questions.add(question)
                await self._uow.flush()

                # Update session context
                session.merge_context({"last_question_id": str(question.id)})
                await self._uow.interview_sessions.update(session)
                events = question.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(question)

        except (NotFoundException, ForbiddenException, ConflictException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def generate_next_question(
        self,
        session_id: UUID,
        user_id: UUID,
        previous_answer_id: UUID | None = None,
    ) -> QuestionResponse:
        """Adaptively generate the next question."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                self._assert_active(session)

                all_questions = await self._uow.questions.find_by_session(
                    session_id=session_id, skip=0, limit=self.MAX_QUESTIONS + 1
                )
                next_seq = len(all_questions) + 1

                # Force closing question near the end
                if next_seq >= self.MAX_QUESTIONS:
                    q_type = QuestionType.CLOSING
                else:
                    q_type = self._pick_question_type(session, all_questions)

                question = await self._build_question(
                    session=session,
                    q_type=q_type,
                    sequence_number=next_seq,
                    context={"previous_answer_id": str(previous_answer_id)}
                    if previous_answer_id
                    else None,
                )
                await self._uow.questions.add(question)
                await self._uow.flush()

                session.merge_context({"last_question_id": str(question.id)})
                session.increment_question_count()
                await self._uow.interview_sessions.update(session)
                events = question.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(question)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def generate_follow_up_question(
        self, session_id: UUID, answer_id: UUID, user_id: UUID
    ) -> QuestionResponse:
        """Generate a follow-up question based on a specific answer."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                self._assert_active(session)

                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)

                all_questions = await self._uow.questions.find_by_session(
                    session_id=session_id, skip=0, limit=self.MAX_QUESTIONS + 1
                )
                question = await self._build_question(
                    session=session,
                    q_type=QuestionType.FOLLOW_UP,
                    sequence_number=len(all_questions) + 1,
                    context={"follow_up_for_answer_id": str(answer_id)},
                )
                await self._uow.questions.add(question)
                await self._uow.flush()

                session.merge_context({"last_question_id": str(question.id)})
                await self._uow.interview_sessions.update(session)
                events = question.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(question)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def generate_clarification_question(
        self, session_id: UUID, answer_id: UUID, user_id: UUID
    ) -> QuestionResponse:
        """Generate a clarification question for an unclear answer."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                self._assert_active(session)

                answer = await self._uow.answers.get(answer_id)
                if answer is None:
                    raise NotFoundException("Answer", answer_id)

                all_questions = await self._uow.questions.find_by_session(
                    session_id=session_id, skip=0, limit=self.MAX_QUESTIONS + 1
                )
                question = await self._build_question(
                    session=session,
                    q_type=QuestionType.CLARIFICATION,
                    sequence_number=len(all_questions) + 1,
                    context={"clarification_for_answer_id": str(answer_id)},
                )
                await self._uow.questions.add(question)
                await self._uow.flush()

                session.merge_context({"last_question_id": str(question.id)})
                await self._uow.interview_sessions.update(session)
                events = question.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(question)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def generate_closing_question(
        self, session_id: UUID, user_id: UUID
    ) -> QuestionResponse:
        """Generate the closing question."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                self._assert_active(session)

                all_questions = await self._uow.questions.find_by_session(
                    session_id=session_id, skip=0, limit=self.MAX_QUESTIONS + 1
                )
                if len(all_questions) < 3:
                    raise InvalidStateException(
                        "Not enough questions asked to close the interview (minimum 3)",
                        current_state=f"{len(all_questions)}_questions_asked",
                    )

                question = await self._build_question(
                    session=session,
                    q_type=QuestionType.CLOSING,
                    sequence_number=len(all_questions) + 1,
                )
                await self._uow.questions.add(question)
                await self._uow.flush()
                events = question.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(question)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #

    async def get_question(self, question_id: UUID, user_id: UUID) -> QuestionResponse:
        async with self._uow:
            question = await self._uow.questions.get(question_id)
            if question is None:
                raise NotFoundException("Question", question_id)
            await self._assert_question_owner(question, user_id)
        return self._to_response(question)

    async def get_question_context(
        self, question_id: UUID, user_id: UUID
    ) -> QuestionContextResponse:
        async with self._uow:
            question = await self._uow.questions.get(question_id)
            if question is None:
                raise NotFoundException("Question", question_id)
            await self._assert_question_owner(question, user_id)

        ctx = question.context or {}
        return QuestionContextResponse(
            question_id=question.id,
            related_topics=ctx.get("related_topics", []),
            difficulty_justification=ctx.get("difficulty_justification"),
            expected_answer_points=ctx.get("expected_answer_points", []),
        )

    async def list_session_questions(
        self,
        session_id: UUID,
        user_id: UUID,
        pagination: PaginationRequest,
    ) -> QuestionListResponse:
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                questions = await self._uow.questions.find_by_session(
                    session_id=session_id,
                    skip=pagination.skip,
                    limit=pagination.limit,
                )
                total = await self._uow.questions.count_by_session(session_id)

            return QuestionListResponse(
                questions=[self._to_response(q) for q in questions],
                total=total,
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def adjust_difficulty(
        self, session_id: UUID, user_id: UUID, target_difficulty: str
    ) -> None:
        try:
            allowed = {"easy", "medium", "hard"}
            if target_difficulty not in allowed:
                raise ValidationException(
                    f"Invalid difficulty. Allowed: {allowed}",
                    field="target_difficulty",
                )
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                session.merge_context({"target_difficulty": target_difficulty})
                await self._uow.interview_sessions.update(session)

        except (NotFoundException, ForbiddenException, ValidationException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    async def _get_owned_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSession:
        session = await self._uow.interview_sessions.get(session_id)
        if session is None:
            raise NotFoundException("InterviewSession", session_id)
        if session.user_id != user_id:
            raise ForbiddenException("You do not have access to this interview session")
        return session

    async def _assert_question_owner(
        self, question: Question, user_id: UUID
    ) -> None:
        session = await self._uow.interview_sessions.get(question.session_id)
        if session is None or session.user_id != user_id:
            raise ForbiddenException("You do not have access to this question")

    @staticmethod
    def _assert_active(session: InterviewSession) -> None:
        if session.status.value not in _ACTIVE_STATUSES:
            raise InvalidStateException(
                "Interview session is not active",
                current_state=session.status.value,
            )

    @staticmethod
    def _pick_question_type(
        session: InterviewSession, existing: list[Question]
    ) -> QuestionType:
        """Simple adaptive type picker based on interview type and progress."""
        interview_type = session.interview_type.value
        count = len(existing)

        if interview_type == "technical":
            if count < 2:
                return QuestionType.TECHNICAL
            return QuestionType.FOLLOW_UP if count % 3 == 0 else QuestionType.TECHNICAL

        if interview_type == "behavioral":
            return QuestionType.BEHAVIORAL

        # HR / default
        return QuestionType.OPENING if count == 0 else QuestionType.BEHAVIORAL

    async def _build_question(
        self,
        session: InterviewSession,
        q_type: QuestionType,
        sequence_number: int,
        context: dict | None = None,
    ) -> Question:
        """Build a Question entity using LLM or fallback stub text."""
        # Difficulty: prefer context override, else derive from progress
        ctx = session.context or {}
        target_diff = ctx.get("target_difficulty", "medium")
        difficulty = DifficultyLevel(target_diff)

        if self._llm is not None:
            # LLM path (wired in Phase 5)
            question_text = await self._llm.generate_question(
                session=session,
                question_type=q_type,
                difficulty=difficulty,
                context=context,
            )
        else:
            # Stub text for Phase 4 unit tests
            question_text = (
                f"[{q_type.value.upper()} | {difficulty.value}] "
                f"Tell me about your experience with this topic."
            )

        return Question.create(
            session_id=session.id,
            question_text=question_text,
            question_type=q_type,
            difficulty=difficulty,
            sequence_number=sequence_number,
            context=context or {},
        )

    @staticmethod
    def _to_response(question: Question) -> QuestionResponse:
        return QuestionResponse(
            id=question.id,
            session_id=question.session_id,
            question_text=question.question_text,
            question_type=question.question_type.value,
            difficulty=question.difficulty.value,
            sequence_number=question.sequence_number,
            expected_duration_seconds=question.expected_duration_seconds,
            context=question.context or {},
            asked_at=question.asked_at,
            created_at=question.created_at,
            updated_at=question.updated_at,
        )
