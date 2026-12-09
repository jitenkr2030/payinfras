"""
Role-to-permission matrix and resolver.

Permissions are coarse-grained action tokens (e.g. `payments.create`,
`refunds.initiate`, `routing.configure`, `billing.manage`) used by views to
guard write operations. The matrix maps each role to the set of permissions
it grants. Auditors get an empty set; owners get the full set; platform
admins bypass entirely.
"""
from __future__ import annotations

from apps.identity.models import UserRole


# Master permission catalog.
PERMISSIONS = [
    "payments.create", "payments.read",
    "transactions.read", "transactions.export",
    "refunds.initiate", "refunds.read",
    "payouts.initiate", "payouts.read",
    "settlements.read", "settlements.reconcile",
    "reconciliation.run", "reconciliation.read", "reconciliation.export",
    "routing.configure", "routing.read", "routing.simulate",
    "providers.connect", "providers.read", "providers.update",
    "webhooks.configure", "webhooks.read",
    "apikeys.manage", "apikeys.read",
    "billing.manage", "billing.read",
    "analytics.read",
    "audit.read",
    "members.invite", "members.manage",
    "platform.configure",
]


ROLE_PERMISSIONS: dict[str, set[str]] = {
    UserRole.PLATFORM_ADMIN: set(PERMISSIONS) | {"platform.configure"},
    UserRole.MERCHANT_OWNER: {
        "payments.create", "payments.read",
        "transactions.read", "transactions.export",
        "refunds.initiate", "refunds.read",
        "payouts.initiate", "payouts.read",
        "settlements.read", "settlements.reconcile",
        "reconciliation.run", "reconciliation.read", "reconciliation.export",
        "routing.configure", "routing.read", "routing.simulate",
        "providers.connect", "providers.read", "providers.update",
        "webhooks.configure", "webhooks.read",
        "apikeys.manage", "apikeys.read",
        "billing.manage", "billing.read",
        "analytics.read",
        "audit.read",
        "members.invite", "members.manage",
    },
    UserRole.FINANCE_MANAGER: {
        "payments.read",
        "transactions.read", "transactions.export",
        "refunds.initiate", "refunds.read",
        "payouts.initiate", "payouts.read",
        "settlements.read", "settlements.reconcile",
        "reconciliation.run", "reconciliation.read", "reconciliation.export",
        "routing.read",
        "providers.read",
        "webhooks.read",
        "apikeys.read",
        "billing.read",
        "analytics.read",
        "audit.read",
    },
    UserRole.DEVELOPER: {
        "payments.create", "payments.read",
        "transactions.read", "transactions.export",
        "refunds.read",
        "payouts.read",
        "settlements.read",
        "reconciliation.read",
        "routing.read", "routing.simulate",
        "providers.connect", "providers.read",
        "webhooks.configure", "webhooks.read",
        "apikeys.manage", "apikeys.read",
        "analytics.read",
        "audit.read",
    },
    UserRole.OPERATIONS_MANAGER: {
        "payments.read",
        "transactions.read",
        "refunds.read",
        "payouts.read",
        "settlements.read",
        "reconciliation.read",
        "routing.read",
        "providers.read",
        "webhooks.read",
        "analytics.read",
        "audit.read",
    },
    UserRole.AUDITOR: {
        "payments.read",
        "transactions.read", "transactions.export",
        "refunds.read",
        "payouts.read",
        "settlements.read",
        "reconciliation.read", "reconciliation.export",
        "routing.read",
        "providers.read",
        "webhooks.read",
        "apikeys.read",
        "billing.read",
        "analytics.read",
        "audit.read",
    },
}


def permissions_for_role(role: str) -> set[str]:
    return ROLE_PERMISSIONS.get(role, set())


def user_can(user, permission: str, org=None) -> bool:
    """Resolve whether `user` has `permission` in `org` (or globally)."""
    if not user or not user.is_authenticated:
        return False
    if user.is_platform_admin:
        return True
    from apps.organizations.models import OrganizationMember
    qs = OrganizationMember.objects.filter(user=user)
    if org is not None:
        qs = qs.filter(organization=org)
    return any(
        permission in permissions_for_role(m.role)
        for m in qs.select_related("organization")
    )


class PermissionDenied(Exception):
    pass
