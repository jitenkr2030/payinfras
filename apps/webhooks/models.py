"""Webhook models (§7 webhook_endpoints, webhook_deliveries)."""
from __future__ import annotations

import uuid

from django.db import models

from apps.integrations.models import WebhookEndpoint
from apps.merchants.models import Merchant
from apps.payment_intents.models import PaymentIntent


class WebhookDelivery(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        RETRYING = "retrying", "Retrying"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    endpoint = models.ForeignKey(WebhookEndpoint, on_delete=models.CASCADE, related_name="deliveries")
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="webhook_deliveries")
    intent = models.ForeignKey(PaymentIntent, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name="webhook_deliveries")
    event_type = models.CharField(max_length=80)
    payload = models.JSONField(default=dict)
    signature = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    attempt_count = models.PositiveIntegerField(default=0)
    last_response_code = models.IntegerField(null=True, blank=True)
    last_response_body = models.TextField(blank=True)
    last_error = models.CharField(max_length=400, blank=True)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "webhook_deliveries"
        ordering = ["-created_at"]
