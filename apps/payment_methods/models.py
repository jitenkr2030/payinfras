"""Payment-method catalog (UPI, Card, Netbanking, Wallet, EMI)."""
from __future__ import annotations

import uuid

from django.db import models


class PaymentMethod(models.Model):
    class Kind(models.TextChoices):
        UPI = "upi", "UPI"
        CARD = "card", "Card"
        NETBANKING = "netbanking", "Net Banking"
        WALLET = "wallet", "Wallet"
        EMI = "emi", "EMI"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=20, unique=True, choices=Kind.choices)
    display_name = models.CharField(max_length=80)
    is_active = models.BooleanField(default=True)
    countries = models.CharField(max_length=200, default="IN")

    class Meta:
        db_table = "payment_methods"
        ordering = ["display_name"]

    def __str__(self) -> str:
        return self.display_name
