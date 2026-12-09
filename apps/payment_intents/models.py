"""
Payment Intent model.

This is the central record of the unified payment lifecycle. The blueprint
gives a *starting* model (§7) and explicitly says "in production, the design
must also account for currency precision, payment attempts, immutable
financial events, concurrency, provider references, and retention policies."

We extend the starting model here:

- `amount_minor` stores the amount as integer minor units (paise for INR),
  per the financial data rule. Never floats.
- `payment_method` records the requested method (upi, card, ...).
- `return_url` is where the merchant UI should bounce after auth.
- `selected_provider_account` records which provider account the routing
  engine selected, with `provider_payment_id` referencing the provider-side
  record (kept on Transaction rows when an attempt is actually created).
- `attempts` is a counter; the full immutable history lives in
  `transaction_events`.
"""
from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from apps.merchants.models import Merchant
from apps.providers.models import ProviderAccount


class PaymentIntent(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", "Created"
        PROCESSING = "processing", "Processing"
        REQUIRES_ACTION = "requires_action", "Requires action"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.PROTECT, related_name="payment_intents")
    reference = models.CharField(max_length=100)
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.CREATED)
    idempotency_key = models.CharField(max_length=150)
    payment_method = models.CharField(max_length=30, blank=True)
    return_url = models.URLField(blank=True)
    customer = models.JSONField(default=dict, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    description = models.CharField(max_length=300, blank=True)
    selected_provider_account = models.ForeignKey(
        ProviderAccount, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="selected_for_intents",
    )
    attempts = models.PositiveIntegerField(default=0)
    failure_code = models.CharField(max_length=60, blank=True)
    failure_message = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="payment_intents_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payment_intents"
        constraints = [
            models.UniqueConstraint(
                fields=["merchant", "idempotency_key"],
                name="unique_merchant_payment_idempotency",
            ),
        ]
        indexes = [
            models.Index(fields=["merchant", "status"]),
            models.Index(fields=["merchant", "reference"]),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"PI {self.id} ({self.status})"
