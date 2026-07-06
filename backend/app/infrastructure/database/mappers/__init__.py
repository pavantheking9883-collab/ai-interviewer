"""
Entity-ORM Mappers

Bidirectional mappers to convert between domain entities and ORM models.
This maintains the separation between domain and infrastructure layers.

Mappers handle:
- Entity → ORM Model conversion (to_model)
- ORM Model → Entity conversion (to_entity)
- Value object serialization/deserialization
- Nested object mapping
- UUID and datetime handling
"""
from app.infrastructure.database.mappers.user_mapper import UserMapper
from app.infrastructure.database.mappers.resume_mapper import ResumeMapper
from app.infrastructure.database.mappers.interview_session_mapper import InterviewSessionMapper
from app.infrastructure.database.mappers.question_mapper import QuestionMapper
from app.infrastructure.database.mappers.answer_mapper import AnswerMapper
from app.infrastructure.database.mappers.answer_score_mapper import AnswerScoreMapper
from app.infrastructure.database.mappers.interview_report_mapper import InterviewReportMapper

__all__ = [
    "UserMapper",
    "ResumeMapper",
    "InterviewSessionMapper",
    "QuestionMapper",
    "AnswerMapper",
    "AnswerScoreMapper",
    "InterviewReportMapper",
]
