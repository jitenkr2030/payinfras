"""Integration models — outbound webhook endpoints, API versions, inbound URLs."""
from __future__ import annotations

import uuid

from django.db import models

from apps.merchants.models import Merchant
from apps.providers.models import Provider


class WebhookEndpoint(models.Model):
    """Where PayInfras should POST outbound webhooks to for a merchant."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="webhook_endpoints")
    url = models.URLField()
    description = models.CharField(max_length=200, blank=True)
    events = models.JSONField(default=list, help_text="List of event types to deliver; empty = all")
    is_active = models.BooleanField(default=True)
    secret = models.CharField(max_length=80, blank=True, help_text="Used to sign outbound payloads (HMAC-SHA256)")
    api_version = models.CharField(max_length=10, default="v1")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "integration_webhook_endpoints"
        ordering = ["-created_at"]


class ProviderApiVersion(models.Model):
    """Track which API version a merchant uses against a given provider."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="api_versions")
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="provider_api_versions")
    version = models.CharField(max_length=20)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "integration_provider_api_versions"
        unique_together = [("provider", "merchant")]
