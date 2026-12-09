"""Merchant serializers."""
from __future__ import annotations

from rest_framework import serializers

from .models import Merchant


class MerchantSerializer(serializers.ModelSerializer):
    organization = serializers.PrimaryKeyRelatedField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = Merchant
        fields = [
            "id", "organization", "name", "display_name", "merchant_code",
            "default_currency", "country", "website", "support_email",
            "webhook_secret", "verification_status", "billing_plan",
            "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "organization", "merchant_code", "webhook_secret", "verification_status", "created_at", "updated_at"]
