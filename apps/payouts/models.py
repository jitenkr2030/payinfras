"""Payout models (§7 payouts table)."""
from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from apps.merchants.models import Merchant
from apps.providers.models import ProviderAccount


class Payout(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"
        REVERSED = "reversed", "Reversed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.PROTECT, related_name="payouts")
    provider_account = models.ForeignKey(ProviderAccount, on_delete=models.PROTECT, related_name="payouts")
    provider_payout_id = models.CharField(max_length=200, blank=True)
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    reference = models.CharField(max_length=100)
    purpose = models.CharField(max_length=80, default="payout")
    beneficiary = models.JSONField(default=dict)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    idempotency_key = models.CharField(max_length=150)
    failure_code = models.CharField(max_length=60, blank=True)
    failure_message = models.CharField(max_length=300, blank=True)
    provider_response = models.JSONField(default=dict, blank=True)
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name="payouts_initiated")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payouts"
        constraints = [
            models.UniqueConstraint(fields=["merchant", "idempotency_key"], name="unique_merchant_payout_idempotency"),
        ]
        ordering = ["-created_at"]
