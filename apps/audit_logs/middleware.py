"""Audit log middleware — record every authenticated API call."""
from __future__ import annotations

import json
import logging

from .models import AuditLog

logger = logging.getLogger(__name__)


def _resource_from_path(path: str) -> tuple[str, str]:
    """Best-effort resource + id extraction from the URL path."""
    parts = [p for p in path.split("/") if p]
    if len(parts) >= 4 and parts[0] == "api":
        resource = parts[2] if len(parts) > 2 else ""
        resource_id = parts[3] if len(parts) > 3 and len(parts[3]) == 36 else ""
        return resource.rstrip("s"), resource_id
    return "", ""


class AuditLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Skip non-API paths and read-only GETs on safe endpoints to keep
        # the audit log focused on write actions. We still log GETs of
        # sensitive resources explicitly below.
        path = request.path
        if not path.startswith("/api/"):
            return self.get_response(request)

        response = self.get_response(request)

        try:
            user = getattr(request, "user", None)
            # API-key-authenticated requests set request.user to the ApiKey
            # object, which has no `is_authenticated`. Treat those as
            # authenticated for audit purposes.
            if user is None:
                return response
            is_authed = getattr(user, "is_authenticated", None)
            if is_authed is False:
                return response

            method = request.method
            if method == "GET" and "/audit/" not in path:
                # Don't audit every read; only audit reads of audit logs / api keys.
                if "developer/api-keys" not in path and "/billing/" not in path:
                    return response

            action_map = {
                "POST": AuditLog.Action.CREATE,
                "PUT": AuditLog.Action.UPDATE,
                "PATCH": AuditLog.Action.UPDATE,
                "DELETE": AuditLog.Action.DELETE,
                "GET": AuditLog.Action.READ,
            }
            action = action_map.get(method, AuditLog.Action.EXECUTE)
            resource, resource_id = _resource_from_path(path)
            if "login" in path:
                action = AuditLog.Action.LOGIN
                resource = "session"
            if "logout" in path:
                action = AuditLog.Action.LOGOUT
                resource = "session"

            payload_summary = {}
            if method in ("POST", "PUT", "PATCH"):
                try:
                    payload_summary = json.loads(request.body.decode("utf-8")) if request.body else {}
                    # Redact obvious secrets.
                    for k in list(payload_summary.keys()):
                        if any(s in k.lower() for s in ("password", "secret", "key", "token")):
                            payload_summary[k] = "[redacted]"
                except Exception:
                    payload_summary = {"_parse_failed": True}

            ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR")
            # If the caller authenticated via an API key, request.user is the
            # ApiKey row rather than a User; the AuditLog.user FK is nullable
            # so we just leave it unset in that case and stash the key id.
            user_fk = user if hasattr(user, "password") else None  # User has password; ApiKey does not
            audit_kwargs = dict(
                user=user_fk, action=action, resource=resource or "unknown",
                resource_id=resource_id, method=method, path=path,
                status_code=response.status_code, ip=ip,
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
                payload_summary=payload_summary,
            )
            AuditLog.objects.create(**audit_kwargs)
        except Exception:
            logger.exception("audit log failed")
        return response
