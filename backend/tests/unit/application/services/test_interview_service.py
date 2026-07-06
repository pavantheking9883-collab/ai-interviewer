"""
Unit tests for InterviewService
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone

from app.application.dtos.interview_dtos import StartInterviewRequest
from app.application.common.exceptions import (
    ConflictException,
    ForbiddenException,
    InvalidStateException,
    NotFoundException,
)
from app.application.services.implementations.interview_service import InterviewService
from app.domain.entities.interview_session import InterviewSession
from app.domain.value_objects.interview_types import InterviewType, SessionStatus


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _make_session(
    user_id=None,
    status: str = "pending",
    interview_type: str = "technical",
) -> InterviewSession:
    s = MagicMock(spec=InterviewSession)
    s.id = uuid4()
    s.user_id = user_id or uuid4()
    s.interview_type = InterviewType(interview_type)
    s.status = SessionStatus(status)
    s.resume_id = None
    s.job_description_id = None
    s.started_at = None
    s.completed_at = None
    s.duration_seconds = None
    s.total_questions = 0
    s.total_answers = 0
    s.context = {}
    s.created_at = datetime.now(tz=timezone.utc)
    s.updated_at = datetime.now(tz=timezone.utc)
    s.collect_events = MagicMock(return_value=[])
    s.start = MagicMock()
    s.pause = MagicMock()
    s.resume = MagicMock()
    s.complete = MagicMock()
    s.cancel = MagicMock()
    s.merge_context = MagicMock()
    return s


def _make_uow(session=None, active_sessions=None):
    uow = AsyncMock()
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)
    uow.interview_sessions = AsyncMock()
    uow.interview_sessions.get = AsyncMock(return_value=session)
    uow.interview_sessions.add = AsyncMock()
    uow.interview_sessions.update = AsyncMock()
    uow.interview_sessions.find_active_by_user = AsyncMock(
        return_value=active_sessions or []
    )
    uow.interview_sessions.find_by_user = AsyncMock(return_value=[session] if session else [])
    uow.interview_sessions.count_by_user = AsyncMock(return_value=1 if session else 0)
    uow.flush = AsyncMock()
    return uow


def _make_service(uow):
    dispatcher = AsyncMock()
    dispatcher.dispatch_many = AsyncMock()
    return InterviewService(uow=uow, event_dispatcher=dispatcher)


# ------------------------------------------------------------------ #
# create_session()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_create_session_success():
    """Creating a session when no active session exists succeeds."""
    user_id = uuid4()
    session = _make_session(user_id=user_id)
    uow = _make_uow(active_sessions=[])

    with MagicMock() as mock_create:
        from unittest.mock import patch
        with patch(
            "app.application.services.implementations.interview_service.InterviewSession.create",
            return_value=session,
        ):
            svc = _make_service(uow)
            result = await svc.create_session(
                user_id,
                StartInterviewRequest(interview_type="technical"),
            )

    assert result.interview_type == "technical"


@pytest.mark.asyncio
async def test_create_session_blocks_duplicate_active():
    """Creating a session when one is already active raises ConflictException."""
    user_id = uuid4()
    existing = _make_session(user_id=user_id, status="in_progress")
    uow = _make_uow(active_sessions=[existing])
    svc = _make_service(uow)

    with pytest.raises(ConflictException):
        await svc.create_session(
            user_id,
            StartInterviewRequest(interview_type="hr"),
        )


# ------------------------------------------------------------------ #
# get_session()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_get_session_not_found_raises():
    """Getting a non-existent session raises NotFoundException."""
    uow = _make_uow(session=None)
    svc = _make_service(uow)

    with pytest.raises(NotFoundException):
        await svc.get_session(uuid4(), uuid4())


@pytest.mark.asyncio
async def test_get_session_wrong_user_raises_forbidden():
    """Getting another user's session raises ForbiddenException."""
    session = _make_session(user_id=uuid4())
    uow = _make_uow(session=session)
    svc = _make_service(uow)

    with pytest.raises(ForbiddenException):
        await svc.get_session(session.id, uuid4())  # different user_id


# ------------------------------------------------------------------ #
# start_session()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_start_session_calls_domain_start():
    """Starting a session calls session.start() and persists."""
    user_id = uuid4()
    session = _make_session(user_id=user_id, status="pending")
    uow = _make_uow(session=session)
    svc = _make_service(uow)

    await svc.start_session(session.id, user_id)

    session.start.assert_called_once()
    uow.interview_sessions.update.assert_awaited_once()


# ------------------------------------------------------------------ #
# pause_session() / resume_session()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_pause_session_calls_domain_pause():
    user_id = uuid4()
    session = _make_session(user_id=user_id, status="in_progress")
    uow = _make_uow(session=session)
    svc = _make_service(uow)

    await svc.pause_session(session.id, user_id, reason="bio break")

    session.pause.assert_called_once_with(reason="bio break")


@pytest.mark.asyncio
async def test_resume_session_calls_domain_resume():
    user_id = uuid4()
    session = _make_session(user_id=user_id, status="paused")
    uow = _make_uow(session=session)
    svc = _make_service(uow)

    await svc.resume_session(session.id, user_id)

    session.resume.assert_called_once()


# ------------------------------------------------------------------ #
# complete_session() / cancel_session()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_complete_session_calls_domain_complete():
    user_id = uuid4()
    session = _make_session(user_id=user_id, status="in_progress")
    uow = _make_uow(session=session)
    svc = _make_service(uow)

    await svc.complete_session(session.id, user_id)

    session.complete.assert_called_once()


@pytest.mark.asyncio
async def test_cancel_session_calls_domain_cancel():
    user_id = uuid4()
    session = _make_session(user_id=user_id, status="in_progress")
    uow = _make_uow(session=session)
    svc = _make_service(uow)

    await svc.cancel_session(session.id, user_id, reason="test cancel")

    session.cancel.assert_called_once_with(reason="test cancel")


# ------------------------------------------------------------------ #
# update_session_context()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_update_context_non_active_raises_invalid_state():
    """Updating context on a completed session raises InvalidStateException."""
    user_id = uuid4()
    session = _make_session(user_id=user_id, status="completed")
    uow = _make_uow(session=session)
    svc = _make_service(uow)

    with pytest.raises(InvalidStateException):
        await svc.update_session_context(session.id, user_id, {"key": "val"})
