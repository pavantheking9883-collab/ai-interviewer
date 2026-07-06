"""
Unit tests for ScoringService
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone

from app.application.common.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
)
from app.application.services.implementations.scoring_service import ScoringService
from app.domain.entities.answer import Answer
from app.domain.entities.answer_score import AnswerScore
from app.domain.entities.interview_session import InterviewSession
from app.domain.entities.question import Question
from app.domain.value_objects.score import Score


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _make_answer(question_id=None, session_id=None) -> Answer:
    a = MagicMock(spec=Answer)
    a.id = uuid4()
    a.question_id = question_id or uuid4()
    a.session_id = session_id or uuid4()
    a.answer_text = "A detailed answer."
    a.is_scored = False
    a.mark_scored = MagicMock()
    a.created_at = datetime.now(tz=timezone.utc)
    a.updated_at = datetime.now(tz=timezone.utc)
    return a


def _make_score(answer_id=None) -> AnswerScore:
    s = MagicMock(spec=AnswerScore)
    s.id = uuid4()
    s.answer_id = answer_id or uuid4()
    s.relevance_score = Score(value=70)
    s.depth_score = Score(value=65)
    s.clarity_score = Score(value=72)
    s.confidence_score = Score(value=68)
    s.overall_score = Score(value=69)
    s.feedback = "Good answer overall."
    s.scored_at = datetime.now(tz=timezone.utc)
    s.created_at = datetime.now(tz=timezone.utc)
    s.updated_at = datetime.now(tz=timezone.utc)
    s.collect_events = MagicMock(return_value=[])
    return s


def _make_question(session_id=None) -> Question:
    q = MagicMock(spec=Question)
    q.id = uuid4()
    q.session_id = session_id or uuid4()
    return q


def _make_session(user_id=None) -> InterviewSession:
    s = MagicMock(spec=InterviewSession)
    s.id = uuid4()
    s.user_id = user_id or uuid4()
    return s


def _make_uow(answer=None, existing_score=None, question=None, session=None):
    uow = AsyncMock()
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)

    uow.answers = AsyncMock()
    uow.answers.get = AsyncMock(return_value=answer)
    uow.answers.update = AsyncMock()

    uow.answer_scores = AsyncMock()
    uow.answer_scores.find_by_answer = AsyncMock(return_value=existing_score)
    uow.answer_scores.find_by_session = AsyncMock(return_value=[existing_score] if existing_score else [])
    uow.answer_scores.find_by_user = AsyncMock(return_value=[existing_score] if existing_score else [])
    uow.answer_scores.add = AsyncMock()
    uow.answer_scores.get = AsyncMock(return_value=existing_score)
    uow.answer_scores.delete = AsyncMock()

    uow.questions = AsyncMock()
    uow.questions.get = AsyncMock(return_value=question)

    uow.interview_sessions = AsyncMock()
    uow.interview_sessions.get = AsyncMock(return_value=session)

    uow.flush = AsyncMock()
    return uow


def _make_service(uow, score_entity=None):
    dispatcher = AsyncMock()
    dispatcher.dispatch_many = AsyncMock()

    svc = ScoringService(uow=uow, event_dispatcher=dispatcher)

    # Patch AnswerScore.create to return our controlled entity
    if score_entity is not None:
        import app.domain.entities.answer_score as mod
        mod.AnswerScore.create = MagicMock(return_value=score_entity)

    return svc


# ------------------------------------------------------------------ #
# score_answer()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_score_answer_success():
    """Scoring an unscored answer creates and persists a score entity."""
    user_id = uuid4()
    session = _make_session(user_id=user_id)
    question = _make_question(session_id=session.id)
    answer = _make_answer(question_id=question.id)
    score = _make_score(answer_id=answer.id)

    uow = _make_uow(answer=answer, existing_score=None, question=question, session=session)
    svc = _make_service(uow, score_entity=score)

    result = await svc.score_answer(answer.id, user_id)

    assert result.overall_score == 69
    uow.answer_scores.add.assert_awaited_once()
    answer.mark_scored.assert_called_once()


@pytest.mark.asyncio
async def test_score_answer_not_found_raises():
    """Missing answer raises NotFoundException."""
    uow = _make_uow(answer=None)
    svc = _make_service(uow)

    with pytest.raises(NotFoundException):
        await svc.score_answer(uuid4(), uuid4())


@pytest.mark.asyncio
async def test_score_answer_already_scored_raises_conflict():
    """Already-scored answer raises ConflictException without force_rescore."""
    user_id = uuid4()
    session = _make_session(user_id=user_id)
    question = _make_question(session_id=session.id)
    answer = _make_answer(question_id=question.id)
    existing_score = _make_score(answer_id=answer.id)

    uow = _make_uow(
        answer=answer,
        existing_score=existing_score,
        question=question,
        session=session,
    )
    svc = _make_service(uow)

    with pytest.raises(ConflictException):
        await svc.score_answer(answer.id, user_id, force_rescore=False)


@pytest.mark.asyncio
async def test_score_answer_wrong_user_raises_forbidden():
    """Scoring another user's answer raises ForbiddenException."""
    session = _make_session(user_id=uuid4())  # different user
    question = _make_question(session_id=session.id)
    answer = _make_answer(question_id=question.id)

    uow = _make_uow(
        answer=answer,
        existing_score=None,
        question=question,
        session=session,
    )
    svc = _make_service(uow)

    with pytest.raises(ForbiddenException):
        await svc.score_answer(answer.id, uuid4())  # different user


# ------------------------------------------------------------------ #
# _calculate_overall()
# ------------------------------------------------------------------ #

def test_calculate_overall_default_weights():
    """Overall score is weighted average of four dimensions."""
    uow = AsyncMock()
    dispatcher = AsyncMock()
    svc = ScoringService(uow=uow, event_dispatcher=dispatcher)

    scores = {
        "relevance": 80,
        "depth": 60,
        "clarity": 70,
        "confidence": 50,
    }
    # weights: relevance=0.30, depth=0.30, clarity=0.20, confidence=0.20
    expected = round(80 * 0.30 + 60 * 0.30 + 70 * 0.20 + 50 * 0.20)
    assert svc._calculate_overall(scores) == expected


# ------------------------------------------------------------------ #
# _build_statistics()
# ------------------------------------------------------------------ #

def test_build_statistics_empty():
    """Empty score list returns zeros."""
    result = ScoringService._build_statistics(
        entity_id=uuid4(), entity_type="session", scores=[]
    )
    assert result.total_scores == 0
    assert result.average_overall == 0.0


def test_build_statistics_distribution():
    """Score distribution buckets are counted correctly."""
    scores = []
    for val in [10, 30, 55, 75, 95]:
        s = MagicMock(spec=AnswerScore)
        s.relevance_score = Score(value=val)
        s.depth_score = Score(value=val)
        s.clarity_score = Score(value=val)
        s.confidence_score = Score(value=val)
        s.overall_score = Score(value=val)
        scores.append(s)

    result = ScoringService._build_statistics(
        entity_id=uuid4(), entity_type="user", scores=scores
    )
    assert result.score_distribution["0-20"] == 1
    assert result.score_distribution["21-40"] == 1
    assert result.score_distribution["41-60"] == 1
    assert result.score_distribution["61-80"] == 1
    assert result.score_distribution["81-100"] == 1
