"""Billing models — SaaS plans, merchant subscriptions, invoices, usage."""
from __future__ import annotations

import uuid

from django.db import models

from apps.merchants.models import Merchant


# Default plan catalogue from §12 (₹/month).
PLAN_CATALOGUE = {
    "free": {"name": "Free", "price_minor": 0, "api_calls_per_month": 1000,
             "description": "For developers"},
    "starter": {"name": "Starter", "price_minor": 99900, "api_calls_per_month": 50_000,
                "description": "For small businesses"},
    "growth": {"name": "Growth", "price_minor": 299900, "api_calls_per_month": 250_000,
               "description": "For growing e-commerce"},
    "business": {"name": "Business", "price_minor": 999900, "api_calls_per_month": 1_000_000,
                 "description": "For established businesses"},
    "enterprise": {"name": "Enterprise", "price_minor": 0, "api_calls_per_month": 0,
                   "description": "Custom pricing for large companies"},
}


class Plan(models.Model):
    code = models.CharField(max_length=30, primary_key=True)
    name = models.CharField(max_length=80)
    price_minor = models.PositiveBigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="INR")
    api_calls_per_month = models.PositiveIntegerField(default=0)
    description = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)


class MerchantSubscription(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAST_DUE = "past_due", "Past due"
        CANCELLED = "cancelled", "Cancelled"
        TRIALING = "trialing", "Trialing"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.OneToOneField(Merchant, on_delete=models.CASCADE, related_name="subscription")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    started_at = models.DateTimeField(auto_now_add=True)
    renews_at = models.DateTimeField(null=True, blank=True)


class Invoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        PAID = "paid", "Paid"
        VOID = "void", "Void"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.PROTECT, related_name="invoices")
    number = models.CharField(max_length=40, unique=True)
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    usage_api_calls = models.PositiveIntegerField(default=0)
    usage_amount_minor = models.PositiveBigIntegerField(default=0)
    issued_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
