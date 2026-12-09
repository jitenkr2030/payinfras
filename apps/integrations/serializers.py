"""Integration serializers."""
from rest_framework import serializers

from .models import ProviderApiVersion, WebhookEndpoint


class WebhookEndpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEndpoint
        fields = ["id", "merchant", "url", "description", "events", "is_active", "secret", "api_version", "created_at", "updated_at"]
        read_only_fields = ["id", "merchant", "secret", "created_at", "updated_at"]


class ProviderApiVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProviderApiVersion
        fields = ["id", "provider", "merchant", "version", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]
