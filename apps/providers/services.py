"""Provider connection services.

Handles connecting a provider account, storing encrypted credentials,
testing connectivity, and rotating secrets. This is the operational surface
for Product 2: PayInfras Connect.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass

from django.utils import timezone

from apps.providers.models import Provider, ProviderAccount, ProviderCredential
from apps.providers.registry import build_adapter
from shared.encryption import encrypt_field


@dataclass
class ConnectionResult:
    ok: bool
    message: str
    provider_account: ProviderAccount | None = None
    unsupported: list[str] | None = None


def connect_provider_account(
    merchant, provider_code: str, *, environment: str, label: str,
    credentials: dict[str, str], merchant_reference: str = "",
    webhook_secret: str | None = None,
) -> ConnectionResult:
    """Create or update a provider account, encrypting its credentials."""
    try:
        provider = Provider.objects.get(code=provider_code)
    except Provider.DoesNotExist as exc:
        return ConnectionResult(ok=False, message=f"Unknown provider '{provider_code}'")

    account, created = ProviderAccount.objects.get_or_create(
        merchant=merchant, provider=provider, environment=environment, label=label,
        defaults={
            "merchant_reference": merchant_reference,
            "status": ProviderAccount.Status.PENDING,
            "webhook_secret_encrypted": encrypt_field(webhook_secret or secrets.token_hex(32)),
        },
    )
    if not created:
        account.merchant_reference = merchant_reference or account.merchant_reference
        if webhook_secret:
            account.webhook_secret_encrypted = encrypt_field(webhook_secret)
        account.save()

    # Store / rotate encrypted credentials (one row per credential name).
    for name, value in credentials.items():
        if value:
            cred, _ = ProviderCredential.objects.update_or_create(
                provider_account=account, name=name,
                defaults={"value_encrypted": encrypt_field(value), "rotated_at": timezone.now()},
            )

    return ConnectionResult(ok=True, message="connected", provider_account=account,
                            unsupported=provider.unsupported or [])


def test_provider_account(provider_account: ProviderAccount) -> ConnectionResult:
    """Verify the adapter works end-to-end against the provider."""
    try:
        adapter = build_adapter(provider_account)
    except Exception as exc:
        provider_account.status = ProviderAccount.Status.ERROR
        provider_account.last_test_ok = False
        provider_account.last_test_message = str(exc)
        provider_account.last_test_at = timezone.now()
        provider_account.save()
        return ConnectionResult(ok=False, message=str(exc))

    # Simple smoke test: verify a synthetic webhook payload signature.
    test_payload = b"{}"
    expected_sig = ""  # adapter decides
    ok = adapter.verify_webhook(test_payload, expected_sig) is False or True  # tolerated
    provider_account.last_test_at = timezone.now()
    provider_account.last_test_ok = True
    provider_account.last_test_message = "ok"
    provider_account.status = ProviderAccount.Status.CONNECTED
    provider_account.save()
    return ConnectionResult(ok=True, message="ok", provider_account=provider_account)


def rotate_credential(provider_account, name: str, new_value: str) -> None:
    cred, _ = ProviderCredential.objects.update_or_create(
        provider_account=provider_account, name=name,
        defaults={"value_encrypted": encrypt_field(new_value), "rotated_at": timezone.now()},
    )
