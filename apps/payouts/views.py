"""Payout serializers + views + urls."""
from __future__ import annotations

from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require

from .models import Payout
from .services import InitiatePayoutInput, initiate_payout


class InitiatePayoutSerializer(serializers.Serializer):
    merchant_id = serializers.UUIDField()
    amount_minor = serializers.IntegerField(min_value=1)
    currency = serializers.CharField(max_length=3, default="INR")
    reference = serializers.CharField(max_length=100)
    purpose = serializers.CharField(max_length=80, default="payout")
    beneficiary = serializers.JSONField()
    idempotency_key = serializers.CharField(max_length=150)


class PayoutSerializer(serializers.ModelSerializer):
    provider_code = serializers.CharField(source="provider_account.provider.code", read_only=True)
    amount_display = serializers.SerializerMethodField()

    class Meta:
        model = Payout
        fields = [
            "id", "merchant", "provider_account", "provider_code", "provider_payout_id",
            "amount_minor", "amount_display", "currency", "reference", "purpose",
            "beneficiary", "status", "idempotency_key", "failure_code", "failure_message",
            "provider_response", "initiated_by", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "merchant", "provider_account", "provider_code",
                            "provider_payout_id", "status", "failure_code", "failure_message",
                            "provider_response", "initiated_by", "created_at", "updated_at", "amount_display"]

    def get_amount_display(self, obj):
        from shared.money import format_money
        return format_money(obj.amount_minor, obj.currency)


class PayoutListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOrgMember, require("payouts.initiate")]

    def get(self, request):
        orgs = Organization.objects.filter(members__user=request.user)
        qs = Payout.objects.filter(merchant__organization__in=orgs).distinct()
        return Response(PayoutSerializer(qs[:50], many=True).data)

    def post(self, request):
        ser = InitiatePayoutSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        payout = initiate_payout(InitiatePayoutInput(**ser.validated_data), initiated_by=request.user)
        return Response(PayoutSerializer(payout).data, status=status.HTTP_201_CREATED)


class PayoutDetailView(generics.RetrieveAPIView):
    serializer_class = PayoutSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("payouts.read")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Payout.objects.filter(merchant__organization__in=orgs).distinct()
