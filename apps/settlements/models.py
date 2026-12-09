"""Settlement models — settlements (batches) + settlement_items (§7)."""
from __future__ import annotations

import uuid

from django.db import models

from apps.merchants.models import Merchant
from apps.providers.models import ProviderAccount
from apps.transactions.models import Transaction


class Settlement(models.Model):
    class Status(models.TextChoices):
        EXPECTED = "expected", "Expected"
        PARTIAL = "partial", "Partially settled"
        SETTLED = "settled", "Settled"
        DISPUTED = "disputed", "Disputed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.PROTECT, related_name="settlements")
    provider_account = models.ForeignKey(ProviderAccount, on_delete=models.PROTECT, related_name="settlements")
    provider_settlement_id = models.CharField(max_length=200, blank=True)
    period_start = models.DateField()
    period_end = models.DateField()
    gross_amount_minor = models.PositiveBigIntegerField(default=0)
    fees_minor = models.PositiveBigIntegerField(default=0)
    tax_minor = models.PositiveBigIntegerField(default=0)
    net_amount_minor = models.PositiveBigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="INR")
    utr = models.CharField(max_length=100, blank=True, help_text="Bank UTR / reference number")
    settled_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.EXPECTED)
    raw = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "settlements"
        ordering = ["-period_end"]


class SettlementItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    settlement = models.ForeignKey(Settlement, on_delete=models.CASCADE, related_name="items")
    transaction = models.ForeignKey(Transaction, on_delete=models.PROTECT, related_name="settlement_items",
                                    null=True, blank=True)
    provider_payment_id = models.CharField(max_length=200, blank=True)
    amount_minor = models.PositiveBigIntegerField()
    fees_minor = models.PositiveBigIntegerField(default=0)
    tax_minor = models.PositiveBigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="INR")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "settlement_items"
