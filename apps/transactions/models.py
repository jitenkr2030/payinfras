"""Transaction + TransactionEvent models (§7 transactions, transaction_events)."""
from __future__ import annotations

import uuid

from django.db import models

from apps.payment_intents.models import PaymentIntent
from apps.providers.models import ProviderAccount


class Transaction(models.Model):
    class Status(models.TextChoices):
        INITIATED = "initiated", "Initiated"
        PROCESSING = "processing", "Processing"
        REQUIRES_ACTION = "requires_action", "Requires action"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    intent = models.ForeignKey(PaymentIntent, on_delete=models.CASCADE, related_name="transactions")
    provider_account = models.ForeignKey(ProviderAccount, on_delete=models.PROTECT, related_name="transactions")
    provider_payment_id = models.CharField(max_length=200, blank=True)
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    payment_method = models.CharField(max_length=30, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.INITIATED)
    auth_url = models.URLField(blank=True)
    provider_response = models.JSONField(default=dict, blank=True)
    failure_code = models.CharField(max_length=60, blank=True)
    failure_message = models.CharField(max_length=300, blank=True)
    fees_minor = models.PositiveBigIntegerField(default=0)
    tax_minor = models.PositiveBigIntegerField(default=0)
    settled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "transactions"
        indexes = [
            models.Index(fields=["intent", "status"]),
            models.Index(fields=["provider_account", "status"]),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"TX {self.id} ({self.status})"


class TransactionEvent(models.Model):
    """Immutable lifecycle log entry. Never edited, only appended."""

    class Type(models.TextChoices):
        CREATED = "created", "Created"
        PROCESSING = "processing", "Processing"
        REQUIRES_ACTION = "requires_action", "Requires action"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"
        EXPIRED = "expired", "Expired"
        WEBHOOK_RECEIVED = "webhook_received", "Webhook received"
        ROUTING_DECISION = "routing_decision", "Routing decision"
        DUPLICATE_DETECTED = "duplicate_detected", "Duplicate detected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    intent = models.ForeignKey(PaymentIntent, on_delete=models.CASCADE, related_name="events")
    transaction = models.ForeignKey(
        Transaction, on_delete=models.CASCADE, related_name="events", null=True, blank=True
    )
    type = models.CharField(max_length=30, choices=Type.choices)
    message = models.CharField(max_length=400, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "transaction_events"
        indexes = [models.Index(fields=["intent", "type"])]
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.type} @ {self.created_at:%Y-%m-%d %H:%M:%S}"
