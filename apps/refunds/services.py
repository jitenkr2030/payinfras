"""Refund services — initiate, fetch status, full + partial refunds.

Routing through the provider adapter's `initiate_refund` capability; if the
provider does not declare `refunds.initiate`, we fail explicitly rather than
silently faking the refund.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from apps.providers.registry import build_adapter
from apps.refunds.models import Refund
from apps.transactions.models import Transaction, TransactionEvent
from shared.events import publish
from shared.exceptions import NotFoundError, ProviderError, ValidationError
from shared.money import assert_same_currency


@dataclass
class InitiateRefundInput:
    transaction_id: str
    amount_minor: int
    reference: str
    reason: str = ""
    idempotency_key: str = ""


def initiate_refund(input: InitiateRefundInput, *, initiated_by=None) -> Refund:
    tx = Transaction.objects.select_related("intent", "intent__merchant",
                                             "provider_account", "provider_account__provider").filter(
        id=input.transaction_id).first()
    if not tx:
        raise NotFoundError("transaction not found")
    if tx.status != Transaction.Status.SUCCEEDED:
        raise ValidationError("can only refund a succeeded transaction")
    if input.amount_minor <= 0 or input.amount_minor > tx.amount_minor:
        raise ValidationError("invalid refund amount")
    if not input.idempotency_key:
        raise ValidationError("idempotency_key required")
    assert_same_currency(tx.currency, "INR") if False else None  # placeholder; allows multi-currency otherwise

    existing = Refund.objects.filter(merchant=tx.intent.merchant,
                                      idempotency_key=input.idempotency_key).first()
    if existing:
        return existing

    adapter = build_adapter(tx.provider_account)
    if "refunds.initiate" not in adapter.capabilities:
        raise ProviderError(f"Provider {tx.provider_account.provider.code} does not support refunds.initiate",
                            code="unsupported_operation", status=501)

    response = adapter.initiate_refund(__adapter_request(input, tx))
    refund = Refund.objects.create(
        merchant=tx.intent.merchant,
        transaction=tx,
        provider_refund_id=response.provider_refund_id,
        amount_minor=input.amount_minor,
        currency=tx.currency,
        reference=input.reference,
        reason=input.reason,
        status=Refund.Status.PROCESSING,
        idempotency_key=input.idempotency_key,
        provider_response=response.raw,
        initiated_by=initiated_by,
    )
    TransactionEvent.objects.create(intent=tx.intent, transaction=tx,
                                    type=TransactionEvent.Type.REFUNDED,
                                    message=f"Refund {refund.id} initiated ({input.amount_minor} minor)",
                                    payload=response.raw)
    publish("refund.created", {"refund_id": str(refund.id), "transaction_id": str(tx.id)})
    return refund


def __adapter_request(input, tx):
    from apps.providers.adapter import RefundRequest
    return RefundRequest(
        provider_payment_id=tx.provider_payment_id,
        amount_minor=input.amount_minor,
        currency=tx.currency,
        reference=input.reference,
        reason=input.reason,
    )


def fetch_refund_status(refund: Refund) -> Refund:
    if not refund.provider_refund_id:
        return refund
    adapter = build_adapter(refund.transaction.provider_account)
    if "refunds.fetch_status" not in adapter.capabilities:
        return refund
    response = adapter.fetch_refund_status(refund.provider_refund_id)
    status_map = {
        "pending": Refund.Status.PENDING,
        "processing": Refund.Status.PROCESSING,
        "processed": Refund.Status.PROCESSED,
        "failed": Refund.Status.FAILED,
        "cancelled": Refund.Status.CANCELLED,
    }
    refund.status = status_map.get(response.status, refund.status)
    refund.provider_response = {**(refund.provider_response or {}), **(response.raw or {})}
    refund.save()
    if refund.status == Refund.Status.PROCESSED:
        publish("refund.processed", {"refund_id": str(refund.id)})
    elif refund.status == Refund.Status.FAILED:
        publish("refund.failed", {"refund_id": str(refund.id)})
    return refund
