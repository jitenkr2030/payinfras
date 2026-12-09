"""Routing serializers."""
from rest_framework import serializers

from .models import RoutingDecision, RoutingPerformance, RoutingRule


class RoutingRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoutingRule
        fields = [
            "id", "merchant", "name", "type", "priority", "payment_method",
            "amount_min_minor", "amount_max_minor", "currency",
            "preferred_provider_accounts", "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "merchant", "created_at", "updated_at"]


class RoutingDecisionSerializer(serializers.ModelSerializer):
    selected_provider_account_id = serializers.UUIDField(read_only=True)
    selected_provider_code = serializers.CharField(source="selected_provider_account.provider.code", read_only=True)
    intent_reference = serializers.CharField(source="intent.reference", read_only=True)

    class Meta:
        model = RoutingDecision
        fields = ["id", "intent", "intent_reference", "rule", "selected_provider_account_id",
                  "selected_provider_code", "reason", "candidate_count",
                  "candidates_evaluated", "selected_at"]
        read_only_fields = ["id", "intent", "selected_at", "selected_provider_code", "intent_reference"]


class RoutingPerformanceSerializer(serializers.ModelSerializer):
    provider_code = serializers.CharField(source="provider_account.provider.code", read_only=True)

    class Meta:
        model = RoutingPerformance
        fields = ["id", "merchant", "provider_account", "provider_code",
                  "attempts_30d", "successes_30d", "success_rate_30d",
                  "avg_fee_minor", "updated_at"]
        read_only_fields = ["id", "merchant", "provider_code", "updated_at"]


class SimulateRequestSerializer(serializers.Serializer):
    amount_minor = serializers.IntegerField()
    currency = serializers.CharField(max_length=3, default="INR")
    payment_method = serializers.CharField(max_length=30, required=False, allow_blank=True)
    merchant_id = serializers.UUIDField()
