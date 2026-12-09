"""
Payment intent service.

The central payment lifecycle (§10) lives here. This is the single entry
point that ties idempotency, routing, provider dispatch, immutable event
logging, and webhook confirmation together.

    1. Validate the merchant and payment request.
    2. Check idempotency.
    3. Check the routing policy.
    4. Select an eligible provider.
    5. Create the provider-side payment request.
    6. Return a normalized payment response.
    7. Process the provider webhook (async) → updates status.
    8. Notify the merchant application.

Idempotency, duplicate detection, and risk gating all happen here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from django.db import transaction as db_transaction
from django.utils import timezone

from apps.payment_intents.models import PaymentIntent
from apps.providers.registry import build_adapter
from apps.providers.adapter import CreatePaymentRequest
from apps.risk.services import evaluate_payment_risk
from apps.routing.engine import record_decision, route
from apps.transactions.models import Transaction, TransactionEvent
from shared.events import publish
from shared.exceptions import (IdempotencyReuseError, NotFoundError,
                                ProviderUnavailableError, RiskBlockedError, RoutingError)


@dataclass
class CreateIntentInput:
    merchant_id: str
    amount_minor: int
    currency: str = "INR"
    reference: str = ""
    payment_method: str = ""
    return_url: str = ""
    idempotency_key: str = ""
    customer: dict | None = None
    metadata: dict | None = None
    description: str = ""


def create_intent(input: CreateIntentInput, *, created_by=None) -> PaymentIntent:
    """Validate → idempotency → risk → route → dispatch. Returns the intent."""
    from apps.merchants.models import Merchant
    if not input.amount_minor or input.amount_minor <= 0:
        raise RoutingError("amount_minor must be positive")
    if not input.reference:
        raise RoutingError("reference is required")
    if not input.idempotency_key:
        raise RoutingError("idempotency_key is required")

    merchant = Merchant.objects.filter(id=input.merchant_id).first()
    if not merchant:
        raise NotFoundError("merchant not found")
    if not merchant.is_active:
        raise RoutingError("merchant is not active")

    # Idempotency check: same (merchant, idempotency_key) returns the existing intent.
    existing = PaymentIntent.objects.filter(
        merchant=merchant, idempotency_key=input.idempotency_key
    ).first()
    if existing is not None:
        return existing

    # Risk evaluation (velocity, suspicious patterns) — may block before dispatch.
    risk = evaluate_payment_risk(merchant, input)
    if risk.blocked:
        raise RiskBlockedError(risk.reason)

    intent = PaymentIntent.objects.create(
        merchant=merchant,
        reference=input.reference,
        amount_minor=input.amount_minor,
        currency=input.currency,
        idempotency_key=input.idempotency_key,
        payment_method=input.payment_method,
        return_url=input.return_url,
        customer=input.customer or {},
        metadata=input.metadata or {},
        description=input.description,
        created_by=created_by,
    )
    TransactionEvent.objects.create(intent=intent, type=TransactionEvent.Type.CREATED,
                                    message="Payment intent created")
    publish("payment.created", {"intent_id": str(intent.id), "merchant_id": str(merchant.id)})

    # Risk — duplicate detection (§3 Payment Management): same merchant + amount + reference
    # within a short window flags a warning (does NOT block; just records an event).
    duplicates = PaymentIntent.objects.filter(
        merchant=merchant, reference=input.reference, amount_minor=input.amount_minor,
    ).exclude(id=intent.id).count()
    if duplicates > 0:
        TransactionEvent.objects.create(
            intent=intent, type=TransactionEvent.Type.DUPLICATE_DETECTED,
            message=f"{duplicates} earlier intent(s) share this reference + amount",
        )

    # Route → select provider.
    outcome = route(intent)
    if outcome.provider_account is None:
        intent.status = PaymentIntent.Status.FAILED
        intent.failure_code = "no_eligible_provider"
        intent.failure_message = outcome.reason
        intent.save()
        TransactionEvent.objects.create(intent=intent, type=TransactionEvent.Type.ROUTING_DECISION,
                                        message=outcome.reason)
        raise RoutingError(outcome.reason)

    decision = record_decision(intent, outcome)
    intent.selected_provider_account = outcome.provider_account
    intent.status = PaymentIntent.Status.PROCESSING
    intent.attempts += 1
    intent.save()
    TransactionEvent.objects.create(
        intent=intent, type=TransactionEvent.Type.ROUTING_DECISION,
        message=f"Selected {outcome.provider_account.provider.code} — {outcome.reason}",
        payload={"rule_id": str(decision.rule_id) if decision and decision.rule else None,
                 "candidates_evaluated": outcome.candidates_evaluated},
    )

    # Dispatch to the provider through its adapter — the engine never calls provider code directly.
    adapter = build_adapter(outcome.provider_account)
    adapter_request = CreatePaymentRequest(
        amount_minor=intent.amount_minor, currency=intent.currency,
        reference=intent.reference, payment_method=intent.payment_method,
        return_url=intent.return_url, customer=intent.customer, metadata=intent.metadata,
    )
    try:
        response = adapter.create_payment(adapter_request)
    except Exception as exc:
        intent.status = PaymentIntent.Status.FAILED
        intent.failure_code = "provider_dispatch_failed"
        intent.failure_message = str(exc)
        intent.save()
        TransactionEvent.objects.create(intent=intent, type=TransactionEvent.Type.FAILED,
                                        message=str(exc))
        raise ProviderUnavailableError(str(exc)) from exc

    tx = Transaction.objects.create(
        intent=intent, provider_account=outcome.provider_account,
        provider_payment_id=response.provider_payment_id,
        amount_minor=intent.amount_minor, currency=intent.currency,
        payment_method=intent.payment_method, status=Transaction.Status.PROCESSING,
        auth_url=response.auth_url or "", provider_response=response.raw,
    )
    intent.status = (PaymentIntent.Status.REQUIRES_ACTION if response.auth_url
                      else PaymentIntent.Status.PROCESSING)
    intent.save()
    TransactionEvent.objects.create(
        intent=intent, transaction=tx, type=TransactionEvent.Type.PROCESSING,
        message=f"Provider {outcome.provider_account.provider.code} accepted payment",
        payload=response.raw,
    )
    publish("payment.processing", {"intent_id": str(intent.id), "transaction_id": str(tx.id)})

    # Best-effort: poll the provider for a final status now (the mock adapter
    # is deterministic; in production this happens via webhook + periodic reconciliation).
    try:
        final = adapter.fetch_payment_status(response.provider_payment_id)
        apply_provider_status(tx, final.status, final.raw)
    except Exception:
        pass  # webhook path will settle it.

    return intent


def confirm_intent(intent: PaymentIntent, payment_method_data: dict | None = None) -> PaymentIntent:
    """POST /payment-intents/{id}/confirm/ — confirm an intent awaiting action."""
    if intent.status not in (PaymentIntent.Status.REQUIRES_ACTION, PaymentIntent.Status.PROCESSING):
        return intent
    if not intent.selected_provider_account:
        raise RoutingError("intent has no selected provider")
    adapter = build_adapter(intent.selected_provider_account)
    tx = intent.transactions.order_by("-created_at").first()
    if not tx:
        raise RoutingError("intent has no transaction to confirm")
    response = adapter.confirm_payment(tx.provider_payment_id, payment_method_data or {})
    apply_provider_status(tx, response.status, response.raw)
    intent.refresh_from_db()
    return intent


def apply_provider_status(tx: Transaction, status: str, raw: dict) -> None:
    """Map a provider status onto the transaction + intent + events."""

    status_map = {
        "succeeded": Transaction.Status.SUCCEEDED,
        "failed": Transaction.Status.FAILED,
        "processing": Transaction.Status.PROCESSING,
        "requires_action": Transaction.Status.REQUIRES_ACTION,
        "cancelled": Transaction.Status.CANCELLED,
    }
    new_status = status_map.get(status, Transaction.Status.PROCESSING)
    if new_status == tx.status:
        return
    tx.status = new_status
    tx.provider_response = {**(tx.provider_response or {}), **(raw or {})}
    tx.save()

    intent = tx.intent
    intent_status_map = {
        Transaction.Status.SUCCEEDED: PaymentIntent.Status.SUCCEEDED,
        Transaction.Status.FAILED: PaymentIntent.Status.FAILED,
        Transaction.Status.REQUIRES_ACTION: PaymentIntent.Status.REQUIRES_ACTION,
        Transaction.Status.PROCESSING: PaymentIntent.Status.PROCESSING,
        Transaction.Status.CANCELLED: PaymentIntent.Status.CANCELLED,
    }
    intent.status = intent_status_map.get(new_status, intent.status)
    intent.save()

    event_type_map = {
        Transaction.Status.SUCCEEDED: TransactionEvent.Type.SUCCEEDED,
        Transaction.Status.FAILED: TransactionEvent.Type.FAILED,
        Transaction.Status.REQUIRES_ACTION: TransactionEvent.Type.REQUIRES_ACTION,
        Transaction.Status.PROCESSING: TransactionEvent.Type.PROCESSING,
        Transaction.Status.CANCELLED: TransactionEvent.Type.CANCELLED,
    }
    TransactionEvent.objects.create(intent=intent, transaction=tx,
                                     type=event_type_map[new_status],
                                     message=f"Provider reported status '{status}'",
                                     payload=raw)
    publish_event = {
        Transaction.Status.SUCCEEDED: "payment.succeeded",
        Transaction.Status.FAILED: "payment.failed",
    }.get(new_status)
    if publish_event:
        publish(publish_event, {"intent_id": str(intent.id), "transaction_id": str(tx.id)})

    # Trigger merchant-facing webhook delivery (handled by the webhooks app).
    from apps.webhooks.services import dispatch_payment_webhook
    dispatch_payment_webhook(intent, new_status)
