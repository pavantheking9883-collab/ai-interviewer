"""
Common application layer utilities
"""

from app.application.common.event_dispatcher import (
    EventHandler,
    IEventDispatcher,
    InMemoryEventDispatcher,
)
from app.application.common.exceptions import (
    ApplicationException,
    ConflictException,
    ForbiddenException,
    InvalidStateException,
    NotFoundException,
    RateLimitException,
    ServiceUnavailableException,
    UnauthorizedException,
    ValidationException,
    map_domain_exception,
)
from app.application.common.unit_of_work import IUnitOfWork

__all__ = [
    # Exceptions
    "ApplicationException",
    "ConflictException",
    "ForbiddenException",
    "InvalidStateException",
    "NotFoundException",
    "RateLimitException",
    "ServiceUnavailableException",
    "UnauthorizedException",
    "ValidationException",
    "map_domain_exception",
    # Unit of Work
    "IUnitOfWork",
    # Event Dispatcher
    "IEventDispatcher",
    "InMemoryEventDispatcher",
    "EventHandler",
]
