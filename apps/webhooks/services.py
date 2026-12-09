"""
Webhook services — outbound delivery (signed, retrying) and inbound handling.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import urllib.request
import urllib.error
from typing import Optional

from django.conf import settings
from django.utils import timezone

from apps.integrations.models import WebhookEndpoint
from apps.payment_intents.models import PaymentIntent
from apps.providers.models import ProviderAccount
from apps.providers.registry import build_adapter
from apps.transactions.models import Transaction, TransactionEvent
from apps.webhooks.models import WebhookDelivery

from shared.events import publish


# ---------------------------------------------------------------------------
# Outbound — deliver signed webhooks to merchant endpoints.
# ---------------------------------------------------------------------------
def _sign_payload(payload: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def dispatch_payment_webhook(intent: PaymentIntent, new_status: str) -> Optional[WebhookDelivery]:
    """Find active merchant endpoints for this merchant and enqueue delivery."""
    endpoints = WebhookEndpoint.objects.filter(merchant=intent.merchant, is_active=True)
    if not endpoints.exists():
        return None
    event_type = {
        Transaction.Status.SUCCEEDED: "payment.succeeded",
        Transaction.Status.FAILED: "payment.failed",
        Transaction.Status.REQUIRES_ACTION: "payment.requires_action",
        Transaction.Status.PROCESSING: "payment.processing",
    }.get(new_status, "payment.processing")
    payload_body = {
        "id": str(intent.id),
        "type": event_type,
        "data": {
            "intent_id": str(intent.id),
            "reference": intent.reference,
            "amount_minor": intent.amount_minor,
            "currency": intent.currency,
            "status": intent.status,
            "payment_method": intent.payment_method,
            "provider": (intent.selected_provider_account.provider.code
                         if intent.selected_provider_account else None),
            "created_at": intent.created_at.isoformat(),
        },
    }
    body_bytes = json.dumps(payload_body).encode()
    deliveries = []
    for ep in endpoints:
        if ep.events and event_type not in ep.events:
            continue
        sig = _sign_payload(body_bytes, ep.secret or "")
        delivery = WebhookDelivery.objects.create(
            endpoint=ep, merchant=intent.merchant, intent=intent,
            event_type=event_type, payload=payload_body, signature=sig,
            status=WebhookDelivery.Status.PENDING,
        )
        deliveries.append(delivery)
        _deliver(delivery, body_bytes, ep)
    return deliveries[0] if deliveries else None


def _deliver(delivery: WebhookDelivery, body: bytes, endpoint: WebhookEndpoint) -> None:
    """Synchronous HTTP POST with HMAC signature in `X-PayInfras-Signature`."""
    delivery.attempt_count += 1
    req = urllib.request.Request(
        endpoint.url, data=body,
        headers={"Content-Type": "application/json",
                 "X-PayInfras-Signature": delivery.signature,
                 "X-PayInfras-Event": delivery.event_type,
                 "X-PayInfras-Delivery": str(delivery.id)},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            delivery.last_response_code = resp.status
            delivery.last_response_body = resp.read().decode("utf-8", errors="replace")[:1000]
            delivery.status = WebhookDelivery.Status.SUCCESS if resp.status < 300 else WebhookDelivery.Status.FAILED
    except urllib.error.HTTPError as exc:
        delivery.last_response_code = exc.code
        delivery.last_response_body = (exc.read() or b"").decode("utf-8", errors="replace")[:1000]
        delivery.last_error = str(exc)
        delivery.status = WebhookDelivery.Status.RETRYING
    except Exception as exc:
        delivery.last_error = str(exc)
        delivery.status = WebhookDelivery.Status.RETRYING
    delivery.sent_at = timezone.now()
    delivery.save()


# ---------------------------------------------------------------------------
# Inbound — providers push signed payloads to PayInfras.
# ---------------------------------------------------------------------------
def handle_inbound_webhook(provider_account: ProviderAccount, payload: bytes, signature: str) -> dict:
    """Verify + decode + apply an inbound provider webhook.

    Returns a small summary dict for the inbound view to render.
    """
    adapter = build_adapter(provider_account)
    if "webhooks.verify" not in adapter.capabilities:
        return {"ok": False, "error": "provider does not declare webhooks.verify"}

    if not adapter.verify_webhook(payload, signature):
        return {"ok": False, "error": "signature verification failed"}

    try:
        decoded = json.loads(payload.decode("utf-8")) if payload else {}
    except Exception:
        decoded = {}

    provider_payment_id = (
        decoded.get("payment_id") or decoded.get("paymentId")
        or decoded.get("payload", {}).get("payment_id")
        or decoded.get("data", {}).get("payment_id")
    )
    if not provider_payment_id:
        # Many real webhooks include the entity id in different shapes; the
        # adapter would normalise this in production. We accept unknown
        # payloads as 'received but no transaction to update'.
        return {"ok": True, "verified": True, "matched": False}

    tx = Transaction.objects.filter(provider_payment_id=provider_payment_id).first()
    if not tx:
        return {"ok": True, "verified": True, "matched": False}

    status = decoded.get("status") or decoded.get("event") or "processing"
    from apps.payment_intents.services import apply_provider_status
    apply_provider_status(tx, status, decoded)

    TransactionEvent.objects.create(
        intent=tx.intent, transaction=tx,
        type=TransactionEvent.Type.WEBHOOK_RECEIVED,
        message=f"Provider webhook verified & applied (status={status})",
        payload=decoded,
    )
    publish("webhook.received", {"transaction_id": str(tx.id), "status": status})
    return {"ok": True, "verified": True, "matched": True,
            "transaction_id": str(tx.id), "new_status": tx.status}
