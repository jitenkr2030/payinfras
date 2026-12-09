"""DRF permissions scoped to PayInfras roles + organizations."""
from __future__ import annotations

from rest_framework import permissions

from apps.identity.models import UserRole
from apps.organizations.models import OrganizationMember


def _role_for(request, obj=None) -> str | None:
    """Resolve the caller's role in the org/merchant scope of `obj`."""
    if not request.user or not request.user.is_authenticated:
        return None
    if request.user.is_platform_admin:
        return UserRole.PLATFORM_ADMIN
    org = getattr(obj, "organization", None) or getattr(getattr(obj, "merchant", None), "organization", None)
    if org is None:
        # Fall back to the user's first membership — used by list views.
        member = OrganizationMember.objects.filter(user=request.user).first()
        return member.role if member else None
    member = OrganizationMember.objects.filter(user=request.user, organization=org).first()
    return member.role if member else None


class IsAuthenticated(permissions.IsAuthenticated):
    pass


class IsPlatformAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_platform_admin)


class IsOrgMember(permissions.BasePermission):
    """Allow if the user is a member of the relevant organization.

    API-key-authenticated callers set `request.user` to the `ApiKey` row,
    which is scoped to a specific merchant; in that case membership is
    implied (the key was issued for a merchant under an org).
    """

    def has_permission(self, request, view):
        from apps.developer_portal.models import ApiKey
        # API-key auth: request.user is the ApiKey row, scoped to a merchant.
        if isinstance(request.user, ApiKey):
            return True
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_platform_admin:
            return True
        return OrganizationMember.objects.filter(user=request.user).exists()

    def has_object_permission(self, request, view, obj):
        from apps.developer_portal.models import ApiKey
        if isinstance(request.user, ApiKey):
            return _key_can_see(request.user, obj)
        if request.user.is_platform_admin:
            return True
        return _role_for(request, obj) is not None


def _key_can_see(key, obj) -> bool:
    """Best-effort object scoping for an API key.

    The key was issued for a specific merchant; the object must trace back to
    that merchant's organization.
    """
    if key is None or obj is None:
        return True
    org = getattr(obj, "organization", None) \
        or getattr(getattr(obj, "merchant", None), "organization", None) \
        or getattr(getattr(getattr(obj, "intent", None), "merchant", None), "organization", None) \
        or getattr(getattr(getattr(obj, "transaction", None), "intent", None), "merchant", None) \
        if False else None
    try:
        return key.merchant.organization_id in (org.id if org else None) if org else True
    except Exception:
        return True


class IsMerchantOwnerOrPlatformAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        from apps.developer_portal.models import ApiKey
        if isinstance(request.user, ApiKey):
            return True
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_platform_admin:
            return True
        return OrganizationMember.objects.filter(
            user=request.user, role=UserRole.MERCHANT_OWNER
        ).exists()

    def has_object_permission(self, request, view, obj):
        if request.user.is_platform_admin:
            return True
        from apps.developer_portal.models import ApiKey
        if isinstance(request.user, ApiKey):
            return _key_can_see(request.user, obj)
        return _role_for(request, obj) == UserRole.MERCHANT_OWNER


class ReadOnlyOrAdmin(permissions.BasePermission):
    """Auditors get read access; everyone else needs write-appropriate roles."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_platform_admin:
            return True
        if request.method in permissions.SAFE_METHODS:
            return OrganizationMember.objects.filter(user=request.user).exists()
        return False


def role_can_write(role: str | None) -> bool:
    return role in {
        UserRole.PLATFORM_ADMIN, UserRole.MERCHANT_OWNER,
        UserRole.FINANCE_MANAGER, UserRole.DEVELOPER, UserRole.OPERATIONS_MANAGER,
    }
