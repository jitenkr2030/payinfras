"""Root URL configuration for PayInfras."""
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from config.health import health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health"),
    path("api/v1/auth/", include(("apps.identity.urls", "identity"), namespace="identity-auth")),
    path("api/v1/organizations/", include(("apps.organizations.urls", "organizations"), namespace="organizations")),
    path("api/v1/merchants/", include(("apps.merchants.urls", "merchants"), namespace="merchants")),
    path("api/v1/teams/", include(("apps.teams.urls", "teams"), namespace="teams")),
    path("api/v1/permissions/", include(("apps.permissions.urls", "permissions"), namespace="permissions")),
    path("api/v1/payment-methods/", include(("apps.payment_methods.urls", "payment_methods"), namespace="payment_methods")),
    path("api/v1/providers/", include(("apps.providers.urls", "providers"), namespace="providers")),
    path("api/v1/integrations/", include(("apps.integrations.urls", "integrations"), namespace="integrations")),
    path("api/v1/payment-intents/", include(("apps.payment_intents.urls", "payment_intents"), namespace="payment_intents")),
    path("api/v1/transactions/", include(("apps.transactions.urls", "transactions"), namespace="transactions")),
    path("api/v1/routing/", include(("apps.routing.urls", "routing"), namespace="routing")),
    path("api/v1/refunds/", include(("apps.refunds.urls", "refunds"), namespace="refunds")),
    path("api/v1/payouts/", include(("apps.payouts.urls", "payouts"), namespace="payouts")),
    path("api/v1/settlements/", include(("apps.settlements.urls", "settlements"), namespace="settlements")),
    path("api/v1/reconciliation/", include(("apps.reconciliation.urls", "reconciliation"), namespace="reconciliation")),
    path("api/v1/subscriptions/", include(("apps.subscriptions.urls", "subscriptions"), namespace="subscriptions")),
    path("api/v1/webhooks/", include(("apps.webhooks.urls", "webhooks"), namespace="webhooks")),
    path("api/v1/risk/", include(("apps.risk.urls", "risk"), namespace="risk")),
    path("api/v1/analytics/", include(("apps.analytics.urls", "analytics"), namespace="analytics")),
    path("api/v1/developer/", include(("apps.developer_portal.urls", "developer_portal"), namespace="developer_portal")),
    path("api/v1/billing/", include(("apps.billing.urls", "billing"), namespace="billing")),
    path("api/v1/audit/", include(("apps.audit_logs.urls", "audit_logs"), namespace="audit_logs")),
    path("api/v1/platform/", include(("apps.platform_admin.urls", "platform_admin"), namespace="platform_admin")),
    path("api/v1/notifications/", include(("apps.notifications.urls", "notifications"), namespace="notifications")),
    # Provider inbound webhooks (signed payloads) — different from merchant webhook config.
    path("webhooks/<str:provider_code>/<uuid:provider_account_id>/",
         include(("apps.webhooks.inbound_urls", "inbound_webhooks"), namespace="inbound_webhooks")),
    # Bundled merchant dashboard demo (single-page HTML, no build step).
    path("", TemplateView.as_view(template_name="dashboard/index.html"), name="dashboard"),
]
