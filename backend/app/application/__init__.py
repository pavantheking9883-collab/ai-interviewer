"""
Application Layer

This layer contains:
- DTOs (Data Transfer Objects) for requests/responses
- Application Services (use cases)
- Command/Query handlers
- Event dispatchers
- Transaction management (Unit of Work)

Dependencies:
- Depends on Domain Layer (entities, repositories, events)
- Independent of Infrastructure Layer (dependency inversion)
- Used by Presentation Layer (API controllers)
"""

__all__ = []
