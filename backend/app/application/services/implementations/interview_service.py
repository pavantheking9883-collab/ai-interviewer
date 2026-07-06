"""
Interview Orchestration Service Implementation
"""

from datetime import datetime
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
from app.application.dtos.interview_dtos import (
    InterviewContextResponse,
    InterviewListResponse,
    InterviewSessionResponse,
    InterviewStatisticsResponse,
    StartInterviewRequest,
)
from app.application.services.interfaces.interview_service import IInterviewService
from app.domain.entities.interview_session import InterviewSession
from app.domain.value_objects.interview_types import InterviewType, SessionStatus


# Status strings that are considered "active"
_ACTIVE_STATUSES = {"in_progress", "paused", "completing"}


class InterviewService(IInterviewService):
    """
    Interview orchestration service implementation.

    Owns the full interview session lifecycle:
        pending → in_progress ⇄ paused → completing → completed
        any non-completed state → failed | abandoned
    """

    def __init__(self, uow: IUnitOfWork, event_dispatcher: IEventDispatcher):
        self._uow = uow
        self._events = event_dispatcher

    # ------------------------------------------------------------------ #
    # Session creation / start
    # ------------------------------------------------------------------ #

    async def create_session(
        self, user_id: UUID, request: StartInterviewRequest
    ) -> InterviewSessionResponse:
        """Create a new PENDING interview session."""
        try:
            interview_type = InterviewType(request.interview_type)

            async with self._uow:
                # One active session per user at a time
                active = await self._uow.interview_sessions.find_active_by_user(user_id)
                if active:
                    raise ConflictException(
                        "You already have an active interview session. "
                        "Please complete or cancel it before starting a new one."
                    )

                session = InterviewSession.create(
                    user_id=user_id,
                    interview_type=interview_type,
                    resume_id=request.resume_id,
                    job_description_id=request.job_description_id,
                    difficulty_level=request.difficulty_level,
                )
                await self._uow.interview_sessions.add(session)
                await self._uow.flush()
                events = session.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(session)

        except (ConflictException, ValidationException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def start_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        """Transition session from PENDING → IN_PROGRESS."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                session.start()
                await self._uow.interview_sessions.update(session)
                events = session.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(session)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Pause / resume
    # ------------------------------------------------------------------ #

    async def pause_session(
        self, session_id: UUID, user_id: UUID, reason: str | None = None
    ) -> InterviewSessionResponse:
        """Pause an active session."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                session.pause(reason=reason)
                await self._uow.interview_sessions.update(session)
                events = session.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(session)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def resume_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        """Resume a paused session."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                session.resume()
                await self._uow.interview_sessions.update(session)
                events = session.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(session)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Complete / cancel
    # ------------------------------------------------------------------ #

    async def complete_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        """Complete an interview session; calculate final duration."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                session.complete()
                await self._uow.interview_sessions.update(session)
                events = session.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(session)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def cancel_session(
        self, session_id: UUID, user_id: UUID, reason: str | None = None
    ) -> InterviewSessionResponse:
        """Cancel / abandon a session."""
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)
                session.cancel(reason=reason)
                await self._uow.interview_sessions.update(session)
                events = session.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(session)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #

    async def get_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        async with self._uow:
            session = await self._get_owned_session(session_id, user_id)
        return self._to_response(session)

    async def get_session_context(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewContextResponse:
        async with self._uow:
            session = await self._get_owned_session(session_id, user_id)

        return InterviewContextResponse(
            session_id=session.id,
            context=session.context or {},
            topics_covered=session.context.get("topics_covered", [])
            if session.context
            else [],
            difficulty_progression=session.context.get("difficulty_progression", [])
            if session.context
            else [],
        )

    async def list_user_sessions(
        self,
        user_id: UUID,
        pagination: PaginationRequest,
        status_filter: str | None = None,
        type_filter: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> InterviewListResponse:
        try:
            async with self._uow:
                sessions = await self._uow.interview_sessions.find_by_user(
                    user_id=user_id,
                    skip=pagination.skip,
                    limit=pagination.limit,
                    status=status_filter,
                    interview_type=type_filter,
                    date_from=date_from,
                    date_to=date_to,
                )
                total = await self._uow.interview_sessions.count_by_user(
                    user_id=user_id,
                    status=status_filter,
                    interview_type=type_filter,
                )

            return InterviewListResponse(
                sessions=[self._to_response(s) for s in sessions],
                total=total,
            )

        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_user_statistics(self, user_id: UUID) -> InterviewStatisticsResponse:
        try:
            async with self._uow:
                all_sessions = await self._uow.interview_sessions.find_by_user(
                    user_id=user_id, skip=0, limit=10_000
                )

            total = len(all_sessions)
            completed = [s for s in all_sessions if s.status.value == "completed"]
            durations = [
                s.duration_seconds
                for s in completed
                if s.duration_seconds is not None
            ]
            total_duration = sum(durations)

            # Aggregate by type
            by_type: dict[str, int] = {}
            for s in all_sessions:
                key = s.interview_type.value
                by_type[key] = by_type.get(key, 0) + 1

            return InterviewStatisticsResponse(
                user_id=user_id,
                total_interviews=total,
                completed_interviews=len(completed),
                average_score=None,  # populated by scoring service
                total_duration_minutes=total_duration // 60,
                by_type=by_type,
            )

        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Context update
    # ------------------------------------------------------------------ #

    async def update_session_context(
        self, session_id: UUID, user_id: UUID, context_updates: dict
    ) -> None:
        try:
            async with self._uow:
                session = await self._get_owned_session(session_id, user_id)

                if session.status.value not in _ACTIVE_STATUSES:
                    raise InvalidStateException(
                        "Cannot update context of a non-active session",
                        current_state=session.status.value,
                    )

                session.merge_context(context_updates)
                await self._uow.interview_sessions.update(session)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    async def _get_owned_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSession:
        """Fetch session and assert ownership."""
        session = await self._uow.interview_sessions.get(session_id)
        if session is None:
            raise NotFoundException("InterviewSession", session_id)
        if session.user_id != user_id:
            raise ForbiddenException("You do not have access to this interview session")
        return session

    @staticmethod
    def _to_response(session: InterviewSession) -> InterviewSessionResponse:
        return InterviewSessionResponse(
            id=session.id,
            user_id=session.user_id,
            interview_type=session.interview_type.value,
            status=session.status.value,
            resume_id=session.resume_id,
            job_description_id=session.job_description_id,
            started_at=session.started_at,
            completed_at=session.completed_at,
            duration_seconds=session.duration_seconds,
            total_questions=session.total_questions,
            total_answers=session.total_answers,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )
