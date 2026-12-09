"""
Provider models: provider catalog, merchant provider accounts,
encrypted provider credentials.

Maps to the §7 tables: `provider_accounts`, `provider_credentials`.
"""
from __future__ import annotations

import uuid

from django.db import models

from apps.merchants.models import Merchant
from shared.encryption import encrypt_field, decrypt_field


class Provider(models.Model):
    """Catalog of supported payment providers (Razorpay, Cashfree, ...).

    These are target integrations, not confirmed partnerships. The blueprint
    explicitly calls this out: every integration requires merchant-authorized
    credentials, provider approval and access to the relevant APIs.
    """

    class Environment(models.TextChoices):
        SANDBOX = "sandbox", "Sandbox"
        PRODUCTION = "production", "Production"

    code = models.CharField(max_length=40, primary_key=True)
    display_name = models.CharField(max_length=120)
    countries = models.CharField(max_length=200, default="IN")
    supported_payment_methods = models.JSONField(default=list)
    capabilities = models.JSONField(default=list)
    # Capabilities the provider does NOT support — surfaced explicitly.
    unsupported = models.JSONField(default=list)
    logo_url = models.URLField(blank=True)
    documentation_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "providers"
        ordering = ["display_name"]

    def __str__(self) -> str:
        return self.display_name

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities and capability not in self.unsupported


class ProviderAccount(models.Model):
    """A merchant's connection to a provider (sandbox or production)."""

    class Status(models.TextChoices):
        CONNECTED = "connected", "Connected"
        PENDING = "pending", "Pending verification"
        DISABLED = "disabled", "Disabled"
        ERROR = "error", "Error"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="provider_accounts")
    provider = models.ForeignKey(Provider, on_delete=models.PROTECT, related_name="accounts")
    label = models.CharField(max_length=120, default="Primary")
    environment = models.CharField(
        max_length=20, choices=Provider.Environment.choices, default=Provider.Environment.SANDBOX
    )
    merchant_reference = models.CharField(max_length=120, blank=True,
                                          help_text="Provider-side merchant/account identifier")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    webhook_secret_encrypted = models.TextField(blank=True)
    config = models.JSONField(default=dict)
    priority = models.PositiveIntegerField(default=100)
    last_test_at = models.DateTimeField(null=True, blank=True)
    last_test_ok = models.BooleanField(null=True)
    last_test_message = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "provider_accounts"
        unique_together = [("merchant", "provider", "environment", "label")]
        ordering = ["priority", "created_at"]

    def __str__(self) -> str:
        return f"{self.merchant.name} → {self.provider.code} ({self.environment})"

    @property
    def webhook_secret(self) -> str:
        return decrypt_field(self.webhook_secret_encrypted) if self.webhook_secret_encrypted else ""


class ProviderCredential(models.Model):
    """Encrypted API key/secret pair for a provider account."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider_account = models.ForeignKey(ProviderAccount, on_delete=models.CASCADE, related_name="credentials")
    name = models.CharField(max_length=80, help_text="Logical credential name, e.g. api_key, api_secret")
    value_encrypted = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    rotated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "provider_credentials"
        unique_together = [("provider_account", "name")]
        ordering = ["name"]

    def set_value(self, plaintext: str) -> None:
        self.value_encrypted = encrypt_field(plaintext)

    def get_value(self) -> str:
        return decrypt_field(self.value_encrypted)


class ProviderApiStatus(models.Model):
    """Track provider API availability (Provider API availability row of §3)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="api_statuses")
    environment = models.CharField(max_length=20, choices=Provider.Environment.choices)
    available = models.BooleanField(default=True)
    success_rate_1h = models.FloatField(default=1.0)
    last_incident_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "provider_api_statuses"
        unique_together = [("provider", "environment")]
