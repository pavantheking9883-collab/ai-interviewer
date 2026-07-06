"""
Storage Provider port.

Abstracts object storage (S3, MinIO, local filesystem).
All file I/O in the application goes through this interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class StorageObject:
    """Metadata about a stored object."""
    key: str
    size_bytes: int
    content_type: str
    url: str


class StorageProvider(ABC):
    """Abstract interface for object storage backends."""

    @abstractmethod
    async def save(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> StorageObject:
        """
        Save bytes to storage under the given key.

        Args:
            key:          Storage path, e.g. 'users/{uid}/resumes/{rid}.pdf'
            data:         Raw bytes to store.
            content_type: MIME type.

        Returns:
            StorageObject with metadata and URL.
        """
        raise NotImplementedError

    @abstractmethod
    async def load(self, key: str) -> bytes:
        """
        Load and return raw bytes from storage.

        Raises:
            StorageException: Object not found or I/O failure.
        """
        raise NotImplementedError

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete an object from storage. No-op if key does not exist."""
        raise NotImplementedError

    @abstractmethod
    async def get_presigned_url(self, key: str, ttl_seconds: int = 900) -> str:
        """
        Return a time-limited URL for direct client download.

        Args:
            key:         Storage key of the object.
            ttl_seconds: URL validity window (default 15 minutes).
        """
        raise NotImplementedError

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Return True if an object exists at the given key."""
        raise NotImplementedError

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return provider identifier, e.g. 's3' or 'local'."""
        raise NotImplementedError
