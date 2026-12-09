"""Refund serializers + views + urls."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require

from .models import Refund
from .services import InitiateRefundInput, fetch_refund_status, initiate_refund


class InitiateRefundSerializer(serializers.Serializer):
    transaction_id = serializers.UUIDField()
    amount_minor = serializers.IntegerField(min_value=1)
    reference = serializers.CharField(max_length=100)
    reason = serializers.CharField(max_length=200, required=False, allow_blank=True)
    idempotency_key = serializers.CharField(max_length=150)


class RefundSerializer(serializers.ModelSerializer):
    transaction_id = serializers.UUIDField(source="transaction.id", read_only=True)
    is_full = serializers.BooleanField(read_only=True)
    amount_display = serializers.SerializerMethodField()

    class Meta:
        model = Refund
        fields = [
            "id", "merchant", "transaction_id", "provider_refund_id",
            "amount_minor", "amount_display", "currency", "reference", "reason",
            "status", "idempotency_key", "failure_code", "failure_message",
            "provider_response", "is_full", "initiated_by", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "merchant", "provider_refund_id", "status",
                             "failure_code", "failure_message", "provider_response",
                             "is_full", "initiated_by", "created_at", "updated_at", "amount_display"]

    def get_amount_display(self, obj):
        from shared.money import format_money
        return format_money(obj.amount_minor, obj.currency)


class RefundListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOrgMember, require("refunds.read")]

    def get(self, request):
        orgs = Organization.objects.filter(members__user=request.user)
        qs = Refund.objects.filter(merchant__organization__in=orgs).distinct()
        return Response(RefundSerializer(qs[:50], many=True).data)

    def post(self, request):
        # Manually check write permission; the list above only needs refunds.read.
        from apps.permissions.services import user_can
        if not (request.user.is_platform_admin or user_can(request.user, "refunds.initiate")):
            return Response({"error": {"code": "permission_denied", "message": "refunds.initiate required"}},
                            status=status.HTTP_403_FORBIDDEN)
        ser = InitiateRefundSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        refund = initiate_refund(InitiateRefundInput(**d), initiated_by=request.user)
        return Response(RefundSerializer(refund).data, status=status.HTTP_201_CREATED)


class RefundDetailView(generics.RetrieveAPIView):
    serializer_class = RefundSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("refunds.read")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Refund.objects.filter(merchant__organization__in=orgs).distinct()


class RefundSyncView(APIView):
    """POST /refunds/{id}/sync/ — poll the provider for the latest refund status."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("refunds.read")]

    def post(self, request, id):
        orgs = Organization.objects.filter(members__user=request.user)
        refund = get_object_or_404(Refund, id=id, merchant__organization__in=orgs)
        refund = fetch_refund_status(refund)
        return Response(RefundSerializer(refund).data)
