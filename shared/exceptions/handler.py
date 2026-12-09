"""Central DRF exception handler returning a consistent error envelope."""
from __future__ import annotations

from rest_framework.views import exception_handler as drf_exception_handler

from shared.exceptions import PayInfrasError


def _envelope(code: str, message: str, status: int, extra: dict | None = None):
    body = {
        "error": {
            "code": code,
            "message": message,
            "status": status,
        }
    }
    if extra:
        body["error"].update(extra)
    return body


def payinfras_exception_handler(exc, context):
    # Let DRF render its own DRF exceptions first so we can post-process.
    response = drf_exception_handler(exc, context)

    if isinstance(exc, PayInfrasError):
        from rest_framework.response import Response
        return Response(_envelope(exc.code, str(exc.message), exc.status, exc.extra),
                        status=exc.status)

    if response is not None:
        # Normalise DRF error responses into our envelope.
        data = response.data
        if isinstance(data, dict):
            message = data.get("detail") or data.get("message") or "Request failed"
            code = data.get("code") or "error"
            response.data = _envelope(str(code), str(message), response.status_code)
        elif isinstance(data, list):
            response.data = _envelope("validation_error", " | ".join(str(x) for x in data), response.status_code)
        else:
            response.data = _envelope("error", str(data), response.status_code)
        return response

    # Unknown/unhandled exception.
    from rest_framework.response import Response
    return Response(_envelope("internal_error", "Internal server error", 500), status=500)
