"""
A fully in-process mock adapter used for the demo and tests when
`PAYINFRAS_MOCK_PROVIDER=true`. Every payment it "creates" succeeds with a
deterministic status, webhooks are trivially verified, and settlements are
synthesised. This keeps the platform bootable without real provider
credentials while still exercising the full flow end-to-end.
"""
from __future__ import annotations

import hashlib
import time
import uuid

from apps.providers.adapter import (
    CreatePaymentRequest, PaymentResponse, PayoutRequest, PayoutResponse,
    ProviderAdapter, RefundRequest, RefundResponse, SettlementRecord,
)


class MockProviderAdapter(ProviderAdapter):
    code = "mock"
    capabilities = {
        "payments.create", "payments.fetch_status", "payments.confirm",
        "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
        "settlements.fetch", "payouts.create", "payouts.fetch_status",
        "subscriptions.create",
    }
    supported_payment_methods = {"upi", "card", "netbanking", "wallet"}

    def create_payment(self, request: CreatePaymentRequest) -> PaymentResponse:
        pid = "mock_" + uuid.uuid4().hex
        auth_url = f"https://mock.payinfras.local/checkout/{pid}"
        return PaymentResponse(
            provider_payment_id=pid, status="processing", auth_url=auth_url,
            raw={"amount_minor": request.amount_minor, "currency": request.currency,
                 "reference": request.reference, "method": request.payment_method},
        )

    def fetch_payment_status(self, provider_payment_id: str) -> PaymentResponse:
        # Deterministic: hash the id and return succeeded ~92% of the time.
        hsh = int(hashlib.sha256(provider_payment_id.encode()).hexdigest(), 16)
        bucket = hsh % 100
        if bucket < 92:
            status = "succeeded"
        elif bucket < 97:
            status = "failed"
        else:
            status = "processing"
        return PaymentResponse(provider_payment_id=provider_payment_id, status=status,
                               raw={"bucket": bucket})

    def confirm_payment(self, provider_payment_id, payment_method_data):
        return self.fetch_payment_status(provider_payment_id)

    def initiate_refund(self, request: RefundRequest) -> RefundResponse:
        rid = "mock_rf_" + uuid.uuid4().hex
        return RefundResponse(provider_refund_id=rid, status="pending",
                              amount_minor=request.amount_minor,
                              currency=request.currency,
                              raw={"reference": request.reference})

    def fetch_refund_status(self, provider_refund_id):
        return RefundResponse(provider_refund_id=provider_refund_id, status="processed",
                              amount_minor=0, currency="INR")

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        # Mock signing scheme: hex sha256(payload + webhook_secret).
        secret = getattr(self.account, "webhook_secret", "") or ""
        expected = hashlib.sha256(payload + secret.encode()).hexdigest()
        return signature == expected

    def fetch_settlements(self, since_date: str, until_date: str):
        # Synthesise one settlement per day in the range for demo purposes.
        from datetime import date, timedelta
        records: list[SettlementRecord] = []
        start = date.fromisoformat(since_date)
        end = date.fromisoformat(until_date)
        d = start
        i = 0
        while d <= end:
            amount = 100000 + (i * 137) % 500000  # in paise
            records.append(SettlementRecord(
                provider_settlement_id=f"mock_set_{d.isoformat()}",
                amount_minor=amount, currency="INR",
                settled_at=d.isoformat(), utr=f"MOCKUTR{i:06d}",
                fees_minor=int(amount * 0.02), tax_minor=int(amount * 0.0036),
            ))
            d += timedelta(days=1)
            i += 1
        return records

    def create_payout(self, request: PayoutRequest) -> PayoutResponse:
        return PayoutResponse(provider_payout_id="mock_pay_" + uuid.uuid4().hex,
                              status="queued", raw={"reference": request.reference})

    def fetch_payout_status(self, provider_payout_id):
        return PayoutResponse(provider_payout_id=provider_payout_id, status="processed")
