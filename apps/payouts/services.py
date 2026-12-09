"""Payout services — pick a payout-capable provider and dispatch."""
from __future__ import annotations

from dataclasses import dataclass

from apps.payouts.models import Payout
from apps.providers.models import ProviderAccount
from apps.providers.registry import build_adapter
from apps.providers.adapter import PayoutRequest
from shared.exceptions import NotFoundError, ProviderError, ValidationError


@dataclass
class InitiatePayoutInput:
    merchant_id: str
    amount_minor: int
    currency: str
    reference: str
    beneficiary: dict
    purpose: str = "payout"
    idempotency_key: str = ""


def _pick_payout_provider(merchant) -> ProviderAccount:
    acct = ProviderAccount.objects.filter(
        merchant=merchant,
        status=ProviderAccount.Status.CONNECTED,
        provider__is_active=True,
    ).order_by("priority").first()
    if acct is None:
        raise NotFoundError("No connected payout-capable provider")
    adapter = build_adapter(acct)
    if "payouts.create" not in adapter.capabilities:
        raise ProviderError(f"Provider {acct.provider.code} does not support payouts.create",
                            code="unsupported_operation", status=501)
    return acct


def initiate_payout(input: InitiatePayoutInput, *, initiated_by=None) -> Payout:
    from apps.merchants.models import Merchant
    if input.amount_minor <= 0:
        raise ValidationError("amount must be positive")
    if not input.idempotency_key:
        raise ValidationError("idempotency_key required")
    merchant = Merchant.objects.filter(id=input.merchant_id).first()
    if not merchant:
        raise NotFoundError("merchant not found")
    existing = Payout.objects.filter(merchant=merchant, idempotency_key=input.idempotency_key).first()
    if existing:
        return existing

    acct = _pick_payout_provider(merchant)
    adapter = build_adapter(acct)
    response = adapter.create_payout(PayoutRequest(
        amount_minor=input.amount_minor, currency=input.currency,
        reference=input.reference, beneficiary=input.beneficiary, purpose=input.purpose,
    ))
    payout = Payout.objects.create(
        merchant=merchant, provider_account=acct,
        provider_payout_id=response.provider_payout_id,
        amount_minor=input.amount_minor, currency=input.currency,
        reference=input.reference, purpose=input.purpose,
        beneficiary=input.beneficiary, status=Payout.Status.PROCESSING,
        idempotency_key=input.idempotency_key, provider_response=response.raw,
        initiated_by=initiated_by,
    )
    return payout
