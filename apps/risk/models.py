"""Risk models — rules, alerts, evaluations."""
from __future__ import annotations

import uuid

from django.db import models

from apps.merchants.models import Merchant


class RiskRule(models.Model):
    class Kind(models.TextChoices):
        VELOCITY = "velocity", "Velocity check"
        AMOUNT_THRESHOLD = "amount_threshold", "Amount threshold"
        BLACKLIST = "blacklist", "Blacklist"
        SCORE = "score", "Risk score"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="risk_rules")
    name = models.CharField(max_length=120)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.VELOCITY)
    config = models.JSONField(default=dict, help_text="Threshold values, regex patterns, etc.")
    action = models.CharField(max_length=20, default="review", help_text="block / review / allow")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class RiskAlert(models.Model):
    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="risk_alerts")
    rule = models.ForeignKey(RiskRule, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="alerts")
    subject = models.CharField(max_length=200, help_text="Reference, customer, IP, etc.")
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MEDIUM)
    message = models.CharField(max_length=400)
    payload = models.JSONField(default=dict, blank=True)
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "risk_alerts"
        ordering = ["-created_at"]
