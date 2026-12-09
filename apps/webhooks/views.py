"""Webhook delivery serializers + views + urls."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require

from .models import WebhookDelivery


class WebhookDeliverySerializer(serializers.ModelSerializer):
    endpoint_url = serializers.CharField(source="endpoint.url", read_only=True)

    class Meta:
        model = WebhookDelivery
        fields = ["id", "endpoint", "endpoint_url", "merchant", "intent",
                  "event_type", "payload", "signature", "status", "attempt_count",
                  "last_response_code", "last_response_body", "last_error",
                  "scheduled_for", "sent_at", "created_at"]
        read_only_fields = ["id", "endpoint_url", "signature", "attempt_count",
                             "last_response_code", "last_response_body", "last_error",
                             "sent_at", "created_at"]


class WebhookDeliveryListView(generics.ListAPIView):
    serializer_class = WebhookDeliverySerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("webhooks.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return WebhookDelivery.objects.filter(merchant__organization__in=orgs).distinct()


class WebhookDeliveryDetailView(generics.RetrieveAPIView):
    serializer_class = WebhookDeliverySerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("webhooks.read")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return WebhookDelivery.objects.filter(merchant__organization__in=orgs).distinct()
