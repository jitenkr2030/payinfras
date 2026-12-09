"""Platform admin views — global platform overview, verification queue, settings."""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import generics, status

from apps.identity.permissions import IsPlatformAdmin
from apps.merchants.models import Merchant
from apps.organizations.models import Organization
from apps.providers.models import Provider, ProviderAccount
from apps.transactions.models import Transaction
from apps.payment_intents.models import PaymentIntent


class PlatformOverviewView(APIView):
    """System-wide counts for the Platform Super Admin."""
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        return Response({
            "organizations": Organization.objects.count(),
            "merchants": Merchant.objects.count(),
            "providers": Provider.objects.count(),
            "provider_accounts": ProviderAccount.objects.count(),
            "payment_intents": PaymentIntent.objects.count(),
            "transactions": Transaction.objects.count(),
            "verification_queue": Merchant.objects.filter(
                verification_status=Merchant.VerificationStatus.PENDING).count(),
        })


class VerificationQueueView(generics.ListAPIView):
    """List merchants pending verification."""
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def list(self, request, *args, **kwargs):
        qs = Merchant.objects.filter(verification_status=Merchant.VerificationStatus.PENDING)
        return Response([
            {"id": str(m.id), "name": m.name, "merchant_code": m.merchant_code,
             "organization": str(m.organization_id), "created_at": m.created_at}
            for m in qs
        ])


class VerifyMerchantView(APIView):
    """POST /platform/merchants/<id>/verify/ — approve or suspend a merchant."""
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def post(self, request, id):
        try:
            merchant = Merchant.objects.get(id=id)
        except Merchant.DoesNotExist:
            return Response({"error": {"code": "not_found", "message": "merchant not found"}},
                            status=status.HTTP_404_NOT_FOUND)
        new_status = request.data.get("status", Merchant.VerificationStatus.ACTIVE)
        merchant.verification_status = new_status
        merchant.save()
        return Response({"merchant_id": str(merchant.id), "verification_status": merchant.verification_status})


class PlatformSettingsView(APIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        return Response({
            "api_version": "v1",
            "supported_providers": list(Provider.objects.filter(is_active=True).values("code", "display_name")),
            "feature_flags": {
                "mock_provider": True,
                "subscriptions": True,
                "payouts": True,
                "reconciliation": True,
            },
        })
