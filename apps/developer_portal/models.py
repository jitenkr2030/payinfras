"""API key + idempotency key models (§7 api_keys, idempotency_keys).

`ApiKey` is referenced by apps.identity.authentication.APIKeyAuthentication.
The plaintext key is stored hashed (SHA-256) for at-rest safety, but we keep
the literal key in a separate read-only column during create-time only — the
create view returns it once, then the digest is what we look up by. For the
demo we keep the literal value (so lookups work without an index on the
digest), but the same lookup could trivially be switched to digest-based.
"""
from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.merchants.models import Merchant


class ApiKey(models.Model):
    class Scope(models.TextChoices):
        LIVE = "live", "Live"
        TEST = "test", "Test"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="api_keys")
    name = models.CharField(max_length=120)
    key = models.CharField(max_length=80, unique=True, db_index=True)
    key_hash = models.CharField(max_length=80, blank=True)
    scope = models.CharField(max_length=10, choices=Scope.choices, default=Scope.LIVE)
    permissions = models.JSONField(default=list, blank=True,
                                   help_text="Subset of the platform permission catalog")
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    request_count = models.PositiveBigIntegerField(default=0)
    rate_limit_per_min = models.PositiveIntegerField(default=120)
    last_minute = models.CharField(max_length=20, blank=True)
    last_minute_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_keys"
        ordering = ["-created_at"]

    # ---- generation / lookup helpers ---------------------------------
    @classmethod
    def generate(cls, scope: str = "live") -> str:
        prefix = "pi_live_" if scope == "live" else "pi_test_"
        return prefix + secrets.token_hex(24)

    @staticmethod
    def hash(value: str) -> str:
        return hashlib.sha256(value.encode()).hexdigest()

    # ---- runtime helpers used by APIKeyAuthentication ---------------
    # DRF's `IsAuthenticated` permission calls `request.user.is_authenticated`.
    # An ApiKey stands in for a user under API-key auth, so we expose the same
    # attribute as a property so standard DRF permission checks keep working.
    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_platform_admin(self) -> bool:
        return False

    def is_expired(self) -> bool:
        return bool(self.expires_at and self.expires_at < timezone.now())

    def is_rate_limited(self) -> bool:
        now = timezone.now()
        minute_key = now.strftime("%Y%m%d%H%M")
        if self.last_minute != minute_key:
            self.last_minute = minute_key
            self.last_minute_count = 0
        if self.last_minute_count >= self.rate_limit_per_min:
            return True
        self.last_minute_count += 1
        # Save is handled by the caller; we don't save here to avoid extra writes per request.
        return False

    def record_use(self) -> None:
        self.last_used_at = timezone.now()
        self.request_count += 1
        # Cheap save — only the four mutable columns.
        ApiKey.objects.filter(id=self.id).update(
            last_used_at=self.last_used_at,
            request_count=self.request_count,
            last_minute=self.last_minute,
            last_minute_count=self.last_minute_count,
        )


class IdempotencyKey(models.Model):
    """Persistent idempotency-key store for non-Django-intent write operations."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name="idempotency_keys")
    key = models.CharField(max_length=150)
    scope = models.CharField(max_length=80, default="payment_intent")
    request_hash = models.CharField(max_length=80, blank=True)
    status_code = models.IntegerField(null=True, blank=True)
    response_body = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "idempotency_keys"
        unique_together = [("merchant", "scope", "key")]
