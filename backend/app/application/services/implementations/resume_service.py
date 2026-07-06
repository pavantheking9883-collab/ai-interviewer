"""
Resume Service Implementation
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
from app.application.dtos.resume_dtos import (
    ResumeListResponse,
    ResumeParsedDataResponse,
    ResumeParsingStatusResponse,
    ResumeResponse,
    UploadResumeRequest,
)
from app.application.services.interfaces.resume_service import IResumeService
from app.domain.entities.resume import Resume
from app.domain.value_objects.file_info import FileInfo


class ResumeService(IResumeService):
    """
    Resume service implementation.

    Handles resume upload registration, parsing orchestration, primary-resume
    management, and ownership-guarded access.

    Note: Actual file storage and NLP parsing happen in infrastructure adapters
    (file store + resume parser). This service coordinates the workflow.
    """

    def __init__(self, uow: IUnitOfWork, event_dispatcher: IEventDispatcher):
        self._uow = uow
        self._events = event_dispatcher

    # ------------------------------------------------------------------ #
    # Upload
    # ------------------------------------------------------------------ #

    async def upload_resume(
        self, user_id: UUID, request: UploadResumeRequest
    ) -> ResumeResponse:
        """Register an uploaded resume and queue it for parsing."""
        try:
            file_info = FileInfo(
                name=request.file_name,
                path=request.file_url,
                file_type=request.file_type,
                size_bytes=request.file_size_bytes,
            )

            async with self._uow:
                resume = Resume.create(
                    user_id=user_id,
                    file_info=file_info,
                )
                await self._uow.resumes.add(resume)
                await self._uow.flush()
                events = resume.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(resume)

        except (ValidationException,):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #

    async def get_resume(self, resume_id: UUID, user_id: UUID) -> ResumeResponse:
        """Get resume; verify ownership."""
        try:
            async with self._uow:
                resume = await self._uow.resumes.get(resume_id)
                if resume is None:
                    raise NotFoundException("Resume", resume_id)
                self._assert_owner(resume, user_id)

            return self._to_response(resume)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_parsed_data(
        self, resume_id: UUID, user_id: UUID
    ) -> ResumeParsedDataResponse:
        """Return parsed resume content."""
        try:
            async with self._uow:
                resume = await self._uow.resumes.get(resume_id)
                if resume is None:
                    raise NotFoundException("Resume", resume_id)
                self._assert_owner(resume, user_id)

                if not resume.is_parsed:
                    raise InvalidStateException(
                        "Resume has not been parsed yet",
                        current_state=resume.parsing_status,
                    )

            parsed = resume.parsed_content or {}
            return ResumeParsedDataResponse(
                resume_id=resume.id,
                parsed_data=parsed,
                skills=parsed.get("skills", []),
                experience_years=parsed.get("experience_years"),
                education=parsed.get("education", []),
                work_history=parsed.get("work_history", []),
            )

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_parsing_status(
        self, resume_id: UUID, user_id: UUID
    ) -> ResumeParsingStatusResponse:
        """Return resume parsing status."""
        try:
            async with self._uow:
                resume = await self._uow.resumes.get(resume_id)
                if resume is None:
                    raise NotFoundException("Resume", resume_id)
                self._assert_owner(resume, user_id)

            return ResumeParsingStatusResponse(
                resume_id=resume.id,
                status=resume.parsing_status,
                progress_percentage=resume.parsing_progress,
                error_message=resume.parsing_error,
            )

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_primary_resume(self, user_id: UUID) -> ResumeResponse | None:
        """Return user's primary (active) resume or None."""
        try:
            async with self._uow:
                resume = await self._uow.resumes.find_primary_by_user(user_id)
            return self._to_response(resume) if resume else None

        except Exception as exc:
            raise map_domain_exception(exc)

    async def list_user_resumes(
        self, user_id: UUID, pagination: PaginationRequest
    ) -> ResumeListResponse:
        """List all resumes for a user."""
        try:
            async with self._uow:
                resumes = await self._uow.resumes.find_by_user(
                    user_id=user_id,
                    skip=pagination.skip,
                    limit=pagination.limit,
                )
                total = await self._uow.resumes.count_by_user(user_id)

            return ResumeListResponse(
                resumes=[self._to_response(r) for r in resumes],
                total=total,
            )

        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Mutations
    # ------------------------------------------------------------------ #

    async def trigger_parsing(self, resume_id: UUID, user_id: UUID) -> None:
        """Start the resume parsing pipeline."""
        try:
            async with self._uow:
                resume = await self._uow.resumes.get(resume_id)
                if resume is None:
                    raise NotFoundException("Resume", resume_id)
                self._assert_owner(resume, user_id)

                if resume.parsing_status == "processing":
                    raise ConflictException("Resume parsing is already in progress")

                resume.start_parsing()
                await self._uow.resumes.update(resume)
                events = resume.collect_events()

            await self._events.dispatch_many(events)

        except (NotFoundException, ForbiddenException, ConflictException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def set_primary_resume(
        self, resume_id: UUID, user_id: UUID
    ) -> ResumeResponse:
        """Set a resume as the user's primary resume."""
        try:
            async with self._uow:
                resume = await self._uow.resumes.get(resume_id)
                if resume is None:
                    raise NotFoundException("Resume", resume_id)
                self._assert_owner(resume, user_id)

                # Clear current primary
                current_primary = await self._uow.resumes.find_primary_by_user(user_id)
                if current_primary and current_primary.id != resume_id:
                    current_primary.unset_primary()
                    await self._uow.resumes.update(current_primary)

                resume.set_primary()
                await self._uow.resumes.update(resume)
                events = resume.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(resume)

        except (NotFoundException, ForbiddenException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def delete_resume(self, resume_id: UUID, user_id: UUID) -> None:
        """Soft-delete a resume; block if in active interview."""
        try:
            async with self._uow:
                resume = await self._uow.resumes.get(resume_id)
                if resume is None:
                    raise NotFoundException("Resume", resume_id)
                self._assert_owner(resume, user_id)

                # Check resume is not attached to an active session
                active = await self._uow.interview_sessions.find_active_by_resume(
                    resume_id
                )
                if active:
                    raise InvalidStateException(
                        "Cannot delete resume while it is attached to an active interview",
                        current_state="used_in_active_interview",
                    )

                resume.mark_deleted()
                await self._uow.resumes.delete(resume_id)
                events = resume.collect_events()

            await self._events.dispatch_many(events)

        except (NotFoundException, ForbiddenException, InvalidStateException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _assert_owner(resume: Resume, user_id: UUID) -> None:
        if resume.user_id != user_id:
            raise ForbiddenException("You do not have access to this resume")

    @staticmethod
    def _to_response(resume: Resume) -> ResumeResponse:
        return ResumeResponse(
            id=resume.id,
            user_id=resume.user_id,
            file_name=resume.file_info.name,
            file_type=resume.file_info.file_type,
            file_size_bytes=resume.file_info.size_bytes,
            file_url=resume.file_info.path,
            is_primary=resume.is_primary,
            uploaded_at=resume.uploaded_at,
            parsed_at=resume.parsed_at,
            parsing_status=resume.parsing_status,
            created_at=resume.created_at,
            updated_at=resume.updated_at,
        )
