"""
Base Repository Interface

Generic repository interface for all domain repositories.
"""
from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from uuid import UUID

from app.domain.entities.base import Entity


T = TypeVar("T", bound=Entity)


class IBaseRepository(ABC, Generic[T]):
    """
    Base repository interface for all entities.
    
    Provides standard CRUD operations.
    Concrete repositories can extend this with domain-specific methods.
    """
    
    @abstractmethod
    async def create(self, entity: T) -> T:
        """
        Create a new entity.
        
        Args:
            entity: Entity to create
            
        Returns:
            Created entity
        """
        pass
    
    @abstractmethod
    async def get_by_id(self, entity_id: UUID) -> T | None:
        """
        Get entity by ID.
        
        Args:
            entity_id: Entity ID
            
        Returns:
            Entity if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def update(self, entity: T) -> T:
        """
        Update existing entity.
        
        Args:
            entity: Entity with updated values
            
        Returns:
            Updated entity
        """
        pass
    
    @abstractmethod
    async def delete(self, entity_id: UUID) -> bool:
        """
        Delete entity by ID.
        
        Args:
            entity_id: Entity ID
            
        Returns:
            True if deleted, False if not found
        """
        pass
    
    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> list[T]:
        """
        List all entities with pagination.
        
        Args:
            skip: Number of entities to skip
            limit: Maximum number of entities to return
            
        Returns:
            List of entities
        """
        pass
    
    @abstractmethod
    async def count(self) -> int:
        """
        Count total entities.
        
        Returns:
            Total count
        """
        pass
