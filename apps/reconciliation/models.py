"""Reconciliation models (§7 bank_statements, reconciliation_runs, reconciliation_matches)."""
from __future__ import annotations

import uuid

from django.db import models

from apps.merchants.models import Merchant
from apps.settlements.models import Settlement
from apps.transactions.models import Transaction


class BankStatement(models.Model):
    """Imported bank statement records (UTR-led)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="bank_statements")
    statement_date = models.DateField()
    utr = models.CharField(max_length=100, blank=True)
    description = models.CharField(max_length=300, blank=True)
    amount_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    direction = models.CharField(max_length=10, default="credit")
    raw = models.JSONField(default=dict, blank=True)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "bank_statements"
        ordering = ["-statement_date"]


class ReconciliationRun(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="reconciliation_runs")
    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    total_expected = models.PositiveIntegerField(default=0)
    total_matched = models.PositiveIntegerField(default=0)
    total_unmatched = models.PositiveIntegerField(default=0)
    discrepancies_minor = models.BigIntegerField(default=0)
    summary = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reconciliation_runs"
        ordering = ["-created_at"]


class ReconciliationMatch(models.Model):
    class MatchType(models.TextChoices):
        TRANSACTION_SETTLEMENT = "transaction_settlement", "Transaction ↔ Settlement"
        SETTLEMENT_BANK = "settlement_bank", "Settlement ↔ Bank"
        REFUND = "refund", "Refund"
        FEE = "fee", "Fee/GST"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(ReconciliationRun, on_delete=models.CASCADE, related_name="matches")
    match_type = models.CharField(max_length=30, choices=MatchType.choices)
    transaction = models.ForeignKey(Transaction, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="reconciliation_matches")
    settlement = models.ForeignKey(Settlement, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="reconciliation_matches")
    bank_statement = models.ForeignKey(BankStatement, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name="reconciliation_matches")
    expected_minor = models.BigIntegerField(default=0)
    actual_minor = models.BigIntegerField(default=0)
    discrepancy_minor = models.BigIntegerField(default=0)
    is_matched = models.BooleanField(default=False)
    notes = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reconciliation_matches"
