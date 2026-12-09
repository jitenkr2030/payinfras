"""DRF permission wrappers backed by apps.permissions.services."""
from __future__ import annotations

from rest_framework import permissions

from apps.permissions.services import user_can


class RequirePermission(permissions.BasePermission):
    """Subclass and set `required_permission` on the view to use."""

    required_permission = None

    def has_permission(self, request, view):
        perm = getattr(view, "required_permission", self.required_permission)
        if not perm:
            return True
        from apps.developer_portal.models import ApiKey
        if isinstance(request.user, ApiKey):
            return perm in (request.user.permissions or [])
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_platform_admin:
            return True
        return user_can(request.user, perm)


def require(perm: str):
    class _P(RequirePermission):
        required_permission = perm
    return _P
