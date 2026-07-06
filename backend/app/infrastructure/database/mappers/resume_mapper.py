"""
Resume Entity-ORM Mapper

ORM field names: user_id, file_name, file_url, file_type, file_size_bytes,
                 raw_text, parsed_data, parse_status, is_active
"""
from app.domain.entities.resume import Resume
from app.domain.value_objects.file_info import FileInfo
from app.infrastructure.database.models.resume import ResumeModel

# Map file_type string → MIME type
_EXT_TO_MIME: dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
    "txt": "text/plain",
}
_MIME_TO_EXT: dict[str, str] = {v: k for k, v in _EXT_TO_MIME.items()}


class ResumeMapper:
    """Bidirectional mapper for Resume entity ↔ ResumeModel."""

    @staticmethod
    def to_entity(model: ResumeModel) -> Resume:
        """Convert ORM model → domain entity."""
        # Reconstruct FileInfo from ORM fields
        ext = model.file_type.lower().lstrip(".")
        mime_type = _EXT_TO_MIME.get(ext, "application/pdf")
        size_bytes = model.file_size_bytes or 1  # guard against NULL

        file_info = FileInfo(
            path=model.file_url,
            original_filename=model.file_name,
            size_bytes=size_bytes,
            mime_type=mime_type,
        )

        return Resume(
            id=model.id,
            user_id=model.user_id,
            file_info=file_info,
            parsed_content=model.parsed_data or {},
            is_primary=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
            version=model.version,
        )

    @staticmethod
    def to_model(entity: Resume) -> ResumeModel:
        """Convert domain entity → ORM model."""
        ext = _MIME_TO_EXT.get(entity.file_info.mime_type, "pdf")

        return ResumeModel(
            id=entity.id,
            user_id=entity.user_id,
            file_name=entity.file_info.original_filename,
            file_url=entity.file_info.path,
            file_type=ext,
            file_size_bytes=entity.file_info.size_bytes,
            parsed_data=entity.parsed_content,
            is_active=entity.is_primary,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version,
        )

    @staticmethod
    def update_model(entity: Resume, model: ResumeModel) -> None:
        """Update existing ORM model in-place."""
        ext = _MIME_TO_EXT.get(entity.file_info.mime_type, "pdf")
        model.file_name = entity.file_info.original_filename
        model.file_url = entity.file_info.path
        model.file_type = ext
        model.file_size_bytes = entity.file_info.size_bytes
        model.parsed_data = entity.parsed_content
        model.is_active = entity.is_primary
        model.updated_at = entity.updated_at
        model.version = entity.version
