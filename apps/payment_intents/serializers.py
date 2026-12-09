"""Payment intent serializers — matches the §9 example request."""
from __future__ import annotations

from rest_framework import serializers

from apps.transactions.models import Transaction, TransactionEvent
from apps.payment_intents.models import PaymentIntent


class CreateIntentSerializer(serializers.Serializer):
    """The shape of POST /payment-intents/ (per §9 illustrative request)."""

    merchant_id = serializers.UUIDField()
    amount = serializers.IntegerField(min_value=1, help_text="Amount in minor units (paise for INR)")
    currency = serializers.CharField(max_length=3, default="INR")
    reference = serializers.CharField(max_length=100)
    payment_method = serializers.CharField(max_length=30, required=False, allow_blank=True)
    return_url = serializers.URLField(required=False, allow_blank=True)
    customer = serializers.JSONField(required=False, default=dict)
    metadata = serializers.JSONField(required=False, default=dict)
    description = serializers.CharField(max_length=300, required=False, allow_blank=True)


class TransactionSerializer(serializers.ModelSerializer):
    provider_code = serializers.CharField(source="provider_account.provider.code", read_only=True)

    class Meta:
        model = Transaction
        fields = ["id", "provider_account", "provider_code", "provider_payment_id",
                  "amount_minor", "currency", "payment_method", "status", "auth_url",
                  "failure_code", "failure_message", "fees_minor", "tax_minor",
                  "settled", "created_at", "updated_at"]


class TransactionEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransactionEvent
        fields = ["id", "type", "message", "payload", "created_at"]


class PaymentIntentSerializer(serializers.ModelSerializer):
    merchant_name = serializers.CharField(source="merchant.name", read_only=True)
    selected_provider_code = serializers.SerializerMethodField()
    transactions = TransactionSerializer(many=True, read_only=True)
    events = TransactionEventSerializer(many=True, read_only=True)
    amount_display = serializers.SerializerMethodField()

    class Meta:
        model = PaymentIntent
        fields = [
            "id", "merchant", "merchant_name", "reference", "amount_minor",
            "amount_display", "currency", "status", "idempotency_key",
            "payment_method", "return_url", "customer", "metadata", "description",
            "selected_provider_account", "selected_provider_code", "attempts",
            "failure_code", "failure_message", "transactions", "events",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "status", "idempotency_key", "selected_provider_account",
            "attempts", "failure_code", "failure_message",
            "transactions", "events", "created_at", "updated_at",
            "merchant_name", "selected_provider_code", "amount_display",
        ]

    def get_selected_provider_code(self, obj):
        return obj.selected_provider_account.provider.code if obj.selected_provider_account else None

    def get_amount_display(self, obj):
        from shared.money import format_money
        return format_money(obj.amount_minor, obj.currency)


class ConfirmIntentSerializer(serializers.Serializer):
    payment_method_data = serializers.JSONField(required=False, default=dict)
