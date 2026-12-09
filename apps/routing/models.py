"""Routing models — rules + decisions."""
from __future__ import annotations

import uuid

from django.db import models

from apps.merchants.models import Merchant
from apps.payment_intents.models import PaymentIntent
from apps.providers.models import ProviderAccount


class RoutingRule(models.Model):
    """
    A merchant's routing rule.

    A rule says: when a payment matches `payment_method` / `amount_min_minor`
    / `amount_max_minor` / `currency`, prefer `provider_account` (in
    priority order) and set `priority` to order the rules.

    Example from the blueprint:
        Condition                 | Preferred provider
        UPI payments              | Provider A
        Card payments             | Provider B
        Net banking payments      | Provider C
        Provider A unavailable    | Provider B (failover)
    """

    class Type(models.TextChoices):
        PAYMENT_METHOD = "payment_method", "Payment method"
        AMOUNT_RANGE = "amount_range", "Amount range"
        FALLBACK = "fallback", "Fallback"
        DEFAULT = "default", "Default"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="routing_rules")
    name = models.CharField(max_length=120)
    type = models.CharField(max_length=20, choices=Type.choices, default=Type.DEFAULT)
    priority = models.PositiveIntegerField(default=100)
    payment_method = models.CharField(max_length=30, blank=True,
                                       help_text="Match payments of this method")
    amount_min_minor = models.PositiveBigIntegerField(null=True, blank=True)
    amount_max_minor = models.PositiveBigIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=3, default="INR")
    preferred_provider_accounts = models.JSONField(
        default=list,
        help_text="Ordered list of provider_account UUIDs to try",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "routing_rules"
        ordering = ["priority", "created_at"]


class RoutingDecision(models.Model):
    """Why a provider was selected for a payment intent (auditable)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    intent = models.ForeignKey(PaymentIntent, on_delete=models.CASCADE, related_name="routing_decisions")
    rule = models.ForeignKey(RoutingRule, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="decisions")
    selected_provider_account = models.ForeignKey(
        ProviderAccount, on_delete=models.PROTECT, related_name="routing_decisions"
    )
    reason = models.CharField(max_length=400, blank=True)
    candidate_count = models.PositiveIntegerField(default=0)
    candidates_evaluated = models.JSONField(default=list)
    selected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "routing_decisions"
        ordering = ["-selected_at"]


class RoutingPerformance(models.Model):
    """Per-merchant per-provider success-rate rollup used by cost/success-aware routing."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="routing_performance")
    provider_account = models.ForeignKey(ProviderAccount, on_delete=models.CASCADE, related_name="routing_performance")
    attempts_30d = models.PositiveIntegerField(default=0)
    successes_30d = models.PositiveIntegerField(default=0)
    success_rate_30d = models.FloatField(default=0.0)
    avg_fee_minor = models.PositiveBigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "routing_performance"
        unique_together = [("merchant", "provider_account")]
