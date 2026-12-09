"""Inbound webhook URL routes for providers.

The inbound view receives raw request body + signature header and dispatches
to the webhook service. This endpoint is unauthenticated (it's the provider's
own webhook) but every payload is signature-verified.
"""
from django.urls import path
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.providers.models import ProviderAccount
from apps.webhooks.services import handle_inbound_webhook


@api_view(["POST"])
@permission_classes([AllowAny])
def inbound_webhook_view(request, provider_code, provider_account_id):
    try:
        account = ProviderAccount.objects.select_related("provider").get(
            id=provider_account_id, provider__code=provider_code,
        )
    except ProviderAccount.DoesNotExist:
        return Response({"error": {"code": "not_found", "message": "unknown provider account"}},
                        status=status.HTTP_404_NOT_FOUND)

    # The raw body must be used for signature verification — DRF's parsed body
    # may have re-serialised differently. We read it from the underlying WSGI
    # request.
    raw_body = request.body
    signature = (
        request.META.get("HTTP_X_RAZORPAY_SIGNATURE")
        or request.META.get("HTTP_X_CASHFREE_SIGNATURE")
        or request.META.get("HTTP_X_PAYU_SIGNATURE")
        or request.META.get("HTTP_X_PHONEPE_SIGNATURE")
        or request.META.get("HTTP_X_WEBHOOK_SIGNATURE")
        or ""
    )
    result = handle_inbound_webhook(account, raw_body, signature)
    code = status.HTTP_200_OK if result.get("ok") else status.HTTP_400_BAD_REQUEST
    return Response(result, status=code)


urlpatterns = [
    path("", inbound_webhook_view, name="inbound"),
]
