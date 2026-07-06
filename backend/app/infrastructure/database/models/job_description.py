"""
JobDescriptionModel — ORM mapping for the ``job_descriptions`` table.

Job descriptions can be pasted as text or uploaded as a file.
The JDParser extracts structured requirements (skills, experience, role info)
into ``parsed_data`` (JSONB) for use by the ContextEnricher and PromptBuilder.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ENUM as PGENUM, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import AuditableModel

if TYPE_CHECKING:
    from app.infrastructure.database.models.user import UserModel
    from app.infrastructure.database.models.interview_session import InterviewSessionModel

jd_parse_status_enum = PGENUM(
    "PENDING", "PARSING", "READY", "FAILED",
    name="jd_parse_status",
    create_type=True,
)


class JobDescriptionModel(AuditableModel):
    """
    Persisted job description, optionally linked to interview sessions.

    Relationships:
        user     → UserModel (many-to-one)
        sessions → list[InterviewSessionModel] (one-to-many)
    """

    __tablename__ = "job_descriptions"

    # ── Foreign Keys ────────────────────────────────────────────────────────
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User who created this JD.",
    )

    # ── Content ──────────────────────────────────────────────────────────────
    title: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        comment="Optional job title extracted from the JD.",
    )
    company: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Optional company name.",
    )
    raw_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Full text of the job description as provided by the user.",
    )
    parsed_data: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Structured JD: {required_skills, experience_years, role_level, ...}.",
    )
    parse_status: Mapped[str] = mapped_column(
        jd_parse_status_enum,
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        index=True,
        comment="JD parsing pipeline state.",
    )
    parse_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Error detail if parsing failed.",
    )

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped["UserModel"] = relationship(
        "UserModel",
        lazy="noload",
        foreign_keys=[user_id],
    )
    sessions: Mapped[list["InterviewSessionModel"]] = relationship(
        "InterviewSessionModel",
        back_populates="job_description",
        lazy="noload",
    )

    __table_args__ = (
        {"comment": "Job descriptions pasted or uploaded for use in interview sessions."},
    )
