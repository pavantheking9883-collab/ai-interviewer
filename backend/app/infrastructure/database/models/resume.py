"""
ResumeModel — ORM mapping for the ``resumes`` table.

Maps to domain entity: app.domain.entities.resume.Resume

Table design notes:
- raw_text stores the plain-text extraction from the PDF/DOCX.
- parsed_data stores the structured JSON produced by the ResumeParser
  (skills, experience, education, etc.).  JSONB type allows efficient
  querying and indexing on individual keys.
- parse_status tracks the async parsing pipeline state machine.
- is_active allows users to have multiple resumes but select one as default.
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

parse_status_enum = PGENUM(
    "PENDING", "PARSING", "READY", "FAILED",
    name="parse_status",
    create_type=True,
)


class ResumeModel(AuditableModel):
    """
    Persisted representation of an uploaded resume.

    Relationships:
        user     → UserModel (many-to-one)
        sessions → list[InterviewSessionModel] (one-to-many)
    """

    __tablename__ = "resumes"

    # ── Foreign Keys ────────────────────────────────────────────────────────
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Owner of this resume.",
    )

    # ── File metadata ────────────────────────────────────────────────────────
    file_name: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Original filename as uploaded by the user.",
    )
    file_url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="S3 / local storage URL of the uploaded file.",
    )
    file_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        comment="File extension: pdf | docx | txt.",
    )
    file_size_bytes: Mapped[int | None] = mapped_column(
        nullable=True,
        comment="Size of the uploaded file in bytes.",
    )

    # ── Parsed content ───────────────────────────────────────────────────────
    raw_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Plain-text content extracted from the uploaded file.",
    )
    parsed_data: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Structured resume data: {skills, experience, education, ...}.",
    )
    parse_status: Mapped[str] = mapped_column(
        parse_status_enum,
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        index=True,
        comment="Resume parsing pipeline state: PENDING | PARSING | READY | FAILED.",
    )
    parse_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if parsing failed.",
    )

    # ── Status ───────────────────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        server_default="true",
        comment="True = this is the user's currently active resume.",
    )

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped["UserModel"] = relationship(
        "UserModel",
        back_populates="resumes",
        lazy="noload",
    )
    sessions: Mapped[list["InterviewSessionModel"]] = relationship(
        "InterviewSessionModel",
        back_populates="resume",
        lazy="noload",
    )

    __table_args__ = (
        {"comment": "User-uploaded resumes and their parsed structured data."},
    )
