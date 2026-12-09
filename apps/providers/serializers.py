"""Provider serializers + connection serializers."""
from __future__ import annotations

from rest_framework import serializers

from .models import Provider, ProviderAccount, ProviderCredential


class ProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Provider
        fields = [
            "code", "display_name", "countries", "supported_payment_methods",
            "capabilities", "unsupported", "logo_url", "documentation_url",
            "is_active", "updated_at",
        ]


class ProviderCredentialInputSerializer(serializers.Serializer):
    """Plaintext credentials submitted by the user at connect time; never read back."""
    name = serializers.CharField(max_length=80)
    value = serializers.CharField(max_length=400)


class ConnectProviderSerializer(serializers.Serializer):
    provider_code = serializers.CharField(max_length=40)
    environment = serializers.ChoiceField(choices=Provider.Environment.choices)
    label = serializers.CharField(max_length=120, default="Primary")
    merchant_reference = serializers.CharField(max_length=120, required=False, allow_blank=True)
    webhook_secret = serializers.CharField(max_length=200, required=False, allow_blank=True)
    credentials = ProviderCredentialInputSerializer(many=True)


class ProviderAccountSerializer(serializers.ModelSerializer):
    provider_code = serializers.CharField(source="provider.code", read_only=True)
    provider_display_name = serializers.CharField(source="provider.display_name", read_only=True)
    credential_names = serializers.SerializerMethodField()
    capabilities = serializers.JSONField(source="provider.capabilities", read_only=True)
    unsupported = serializers.JSONField(source="provider.unsupported", read_only=True)

    class Meta:
        model = ProviderAccount
        fields = [
            "id", "merchant", "provider_code", "provider_display_name", "label",
            "environment", "merchant_reference", "status", "priority",
            "capabilities", "unsupported", "credential_names",
            "last_test_at", "last_test_ok", "last_test_message",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "merchant", "status", "credential_names",
            "last_test_at", "last_test_ok", "last_test_message",
            "created_at", "updated_at", "capabilities", "unsupported",
        ]

    def get_credential_names(self, obj):
        return list(obj.credentials.values_list("name", flat=True))
