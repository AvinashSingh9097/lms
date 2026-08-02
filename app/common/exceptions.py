"""
Domain-level exceptions.

Services raise these instead of HTTPException so the business logic stays
framework-agnostic (it doesn't know it's running inside FastAPI/HTTP at all).
main.py registers exception handlers that translate these into HTTP responses.
"""


class DomainError(Exception):
    """Base class for all domain/business-rule errors."""


class NotFoundError(DomainError):
    """Requested entity does not exist."""


class ConflictError(DomainError):
    """Entity already exists / violates a uniqueness constraint."""


class PermissionDeniedError(DomainError):
    """The current user isn't allowed to perform this action."""


class AuthenticationError(DomainError):
    """Credentials are missing or invalid."""


class ValidationError(DomainError):
    """Input violates a business rule (distinct from Pydantic schema validation)."""
