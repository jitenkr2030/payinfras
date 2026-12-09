"""Domain-specific exception types for PayInfras."""
from __future__ import annotations


class PayInfrasError(Exception):
    """Base class for all platform domain errors."""

    default_code = "payinfras_error"
    default_status = 400

    def __init__(self, message: str | None = None, *, code: str | None = None, status: int | None = None,
                 extra: dict | None = None):
        super().__init__(message or self.default_code)
        self.message = message or self.default_code
        self.code = code or self.default_code
        self.status = status or self.default_status
        self.extra = extra or {}


class ValidationError(PayInfrasError):
    default_code = "validation_error"
    default_status = 400


class NotFoundError(PayInfrasError):
    default_code = "not_found"
    default_status = 404


class AuthenticationError(PayInfrasError):
    default_code = "authentication_failed"
    default_status = 401


class PermissionDeniedError(PayInfrasError):
    default_code = "permission_denied"
    default_status = 403


class ConflictError(PayInfrasError):
    default_code = "conflict"
    default_status = 409


class ProviderError(PayInfrasError):
    default_code = "provider_error"
    default_status = 502


class IdempotencyReuseError(ConflictError):
    default_code = "idempotency_reuse"


class ProviderUnavailableError(ProviderError):
    default_code = "provider_unavailable"
    default_status = 503


class RoutingError(PayInfrasError):
    default_code = "routing_error"
    default_status = 422


class RiskBlockedError(PayInfrasError):
    default_code = "risk_blocked"
    default_status = 403
