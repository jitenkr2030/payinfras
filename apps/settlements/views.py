"""Settlement serializers + views + urls."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require
from apps.settlements.models import Settlement, SettlementItem

from .services import expected_settlement_summary, import_settlements


class SettlementItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SettlementItem
        fields = ["id", "transaction", "provider_payment_id", "amount_minor",
                  "fees_minor", "tax_minor", "currency", "created_at"]


class SettlementSerializer(serializers.ModelSerializer):
    provider_code = serializers.CharField(source="provider_account.provider.code", read_only=True)
    items = SettlementItemSerializer(many=True, read_only=True)

    class Meta:
        model = Settlement
        fields = [
            "id", "merchant", "provider_account", "provider_code", "provider_settlement_id",
            "period_start", "period_end", "gross_amount_minor", "fees_minor", "tax_minor",
            "net_amount_minor", "currency", "utr", "settled_at", "status", "items",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "merchant", "items", "created_at", "updated_at", "provider_code"]


class SettlementListView(generics.ListAPIView):
    serializer_class = SettlementSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("settlements.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Settlement.objects.filter(merchant__organization__in=orgs).distinct()


class SettlementDetailView(generics.RetrieveAPIView):
    serializer_class = SettlementSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("settlements.read")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Settlement.objects.filter(merchant__organization__in=orgs).distinct()


class ImportSettlementView(APIView):
    """POST /settlements/import/ — pull provider settlement batches for a date range."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("settlements.reconcile")]

    def post(self, request):
        from apps.providers.models import ProviderAccount
        provider_account_id = request.data.get("provider_account_id")
        since_date = request.data.get("since_date")
        until_date = request.data.get("until_date")
        if not (provider_account_id and since_date and until_date):
            return Response({"error": {"code": "missing_args",
                                        "message": "provider_account_id, since_date, until_date required"}},
                            status=400)
        orgs = Organization.objects.filter(members__user=request.user)
        from django.shortcuts import get_object_or_404
        account = get_object_or_404(ProviderAccount, id=provider_account_id, merchant__organization__in=orgs)
        count = import_settlements(account, since_date, until_date)
        return Response({"imported": count})


class ExpectedSettlementView(APIView):
    """GET /settlements/expected/ — succeeded-but-unsettled rollup."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("settlements.read")]

    def get(self, request):
        from apps.merchants.models import Merchant
        merchant_id = request.query_params.get("merchant_id")
        days = int(request.query_params.get("days", 30))
        orgs = Organization.objects.filter(members__user=request.user)
        merchant = Merchant.objects.filter(id=merchant_id, organization__in=orgs).first()
        if not merchant:
            return Response({"error": {"code": "not_found", "message": "merchant not found"}}, status=404)
        return Response(expected_settlement_summary(merchant, days))
