"""
FileInfo Value Object

Represents file metadata with validation.
"""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FileInfo:
    """
    Immutable file information value object.
    
    Represents file metadata including path, size, and MIME type.
    
    Examples:
        >>> file_info = FileInfo(
        ...     path="/uploads/resume.pdf",
        ...     original_filename="John_Doe_Resume.pdf",
        ...     size_bytes=245678,
        ...     mime_type="application/pdf"
        ... )
        >>> file_info.size_kb
        239.92578125
        >>> file_info.extension
        'pdf'
    """
    
    path: str
    original_filename: str
    size_bytes: int
    mime_type: str
    
    # Common MIME types for resumes
    ALLOWED_MIME_TYPES = {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
    }
    
    # File size limits
    MIN_SIZE_BYTES = 1  # 1 byte
    MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
    
    def __post_init__(self) -> None:
        """Validate file info on creation."""
        # Validate path
        if not self.path:
            raise ValueError("File path cannot be empty")
        if not isinstance(self.path, str):
            raise TypeError(f"Path must be string, got {type(self.path)}")
        
        # Validate filename
        if not self.original_filename:
            raise ValueError("Original filename cannot be empty")
        if not isinstance(self.original_filename, str):
            raise TypeError(f"Filename must be string, got {type(self.original_filename)}")
        
        # Validate size
        if not isinstance(self.size_bytes, int):
            raise TypeError(f"Size must be integer, got {type(self.size_bytes)}")
        if self.size_bytes < self.MIN_SIZE_BYTES:
            raise ValueError(f"File size must be at least {self.MIN_SIZE_BYTES} byte")
        if self.size_bytes > self.MAX_SIZE_BYTES:
            raise ValueError(
                f"File size {self.size_bytes} exceeds maximum "
                f"{self.MAX_SIZE_BYTES} bytes ({self.MAX_SIZE_BYTES / (1024*1024):.0f} MB)"
            )
        
        # Validate MIME type
        if not self.mime_type:
            raise ValueError("MIME type cannot be empty")
        if not isinstance(self.mime_type, str):
            raise TypeError(f"MIME type must be string, got {type(self.mime_type)}")
        if self.mime_type not in self.ALLOWED_MIME_TYPES:
            raise ValueError(
                f"Unsupported MIME type: {self.mime_type}. "
                f"Allowed: {', '.join(self.ALLOWED_MIME_TYPES)}"
            )
    
    def __str__(self) -> str:
        """Return file info as string."""
        return f"{self.original_filename} ({self.size_mb:.2f} MB)"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"FileInfo(path='{self.path}', "
            f"filename='{self.original_filename}', "
            f"size={self.size_bytes})"
        )
    
    @property
    def extension(self) -> str:
        """Get file extension (without dot)."""
        return Path(self.original_filename).suffix.lstrip(".")
    
    @property
    def size_kb(self) -> float:
        """Get file size in kilobytes."""
        return self.size_bytes / 1024
    
    @property
    def size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.size_bytes / (1024 * 1024)
    
    @property
    def is_pdf(self) -> bool:
        """Check if file is PDF."""
        return self.mime_type == "application/pdf"
    
    @property
    def is_word(self) -> bool:
        """Check if file is Word document (.doc or .docx)."""
        return self.mime_type in {
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }
    
    @property
    def is_text(self) -> bool:
        """Check if file is plain text."""
        return self.mime_type == "text/plain"
    
    def with_path(self, new_path: str) -> "FileInfo":
        """
        Create new FileInfo with different path.
        
        Args:
            new_path: New file path
            
        Returns:
            New FileInfo instance with updated path
        """
        return FileInfo(
            path=new_path,
            original_filename=self.original_filename,
            size_bytes=self.size_bytes,
            mime_type=self.mime_type,
        )
    
    @classmethod
    def is_valid_mime_type(cls, mime_type: str) -> bool:
        """
        Check if MIME type is allowed.
        
        Args:
            mime_type: MIME type to check
            
        Returns:
            True if allowed, False otherwise
        """
        return mime_type in cls.ALLOWED_MIME_TYPES
    
    @classmethod
    def is_valid_size(cls, size_bytes: int) -> bool:
        """
        Check if file size is within limits.
        
        Args:
            size_bytes: File size in bytes
            
        Returns:
            True if within limits, False otherwise
        """
        return cls.MIN_SIZE_BYTES <= size_bytes <= cls.MAX_SIZE_BYTES
