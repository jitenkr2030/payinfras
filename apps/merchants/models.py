"""Merchant models.

A merchant is the entity under which provider accounts, payment intents,
refunds, payouts, settlements, etc. are scoped. A merchant belongs to an
organization. The organization may operate multiple merchants (e.g. one
per brand or per business unit).
"""
from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from apps.organizations.models import Organization


class Merchant(models.Model):
    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="merchants")
    name = models.CharField(max_length=200)
    display_name = models.CharField(max_length=200, blank=True)
    merchant_code = models.CharField(max_length=40, unique=True, db_index=True)
    default_currency = models.CharField(max_length=3, default="INR")
    country = models.CharField(max_length=2, default="IN")
    website = models.URLField(blank=True)
    support_email = models.EmailField(blank=True)
    webhook_secret = models.CharField(max_length=80, blank=True)
    verification_status = models.CharField(
        max_length=20, choices=VerificationStatus.choices, default=VerificationStatus.PENDING
    )
    billing_plan = models.CharField(max_length=30, default="starter")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "merchants"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.merchant_code})"

    @property
    def is_active(self) -> bool:
        return self.verification_status == self.VerificationStatus.ACTIVE
