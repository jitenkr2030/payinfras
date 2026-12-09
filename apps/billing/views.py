"""Billing serializers + views + urls."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require

from .models import Invoice, MerchantSubscription, Plan


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = ["code", "name", "price_minor", "currency", "api_calls_per_month", "description", "is_active"]


class MerchantSubscriptionSerializer(serializers.ModelSerializer):
    plan_code = serializers.CharField(source="plan.code", read_only=True)
    plan_name = serializers.CharField(source="plan.name", read_only=True)

    class Meta:
        model = MerchantSubscription
        fields = ["id", "merchant", "plan", "plan_code", "plan_name", "status",
                  "started_at", "renews_at"]
        read_only_fields = ["id", "plan_code", "plan_name", "started_at"]


class InvoiceSerializer(serializers.ModelSerializer):
    amount_display = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = ["id", "merchant", "number", "amount_minor", "amount_display",
                  "currency", "status", "period_start", "period_end",
                  "usage_api_calls", "usage_amount_minor", "issued_at", "paid_at"]
        read_only_fields = ["id", "issued_at", "paid_at", "amount_display"]

    def get_amount_display(self, obj):
        from shared.money import format_money
        return format_money(obj.amount_minor, obj.currency)


class PlanListView(generics.ListAPIView):
    serializer_class = PlanSerializer
    permission_classes = [IsAuthenticated]
    queryset = Plan.objects.filter(is_active=True)


class SubscriptionListView(generics.ListAPIView):
    serializer_class = MerchantSubscriptionSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("billing.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return MerchantSubscription.objects.filter(merchant__organization__in=orgs).distinct()


class InvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("billing.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Invoice.objects.filter(merchant__organization__in=orgs).distinct()
