"""PayU adapter skeleton.

PayU does not natively expose settlements via a single API the same way
Razorpay/Cashfree do, so `settlements.fetch` is *not* declared here.
Settlement reconciliation for PayU is typically done via the SOS (Settlement
On Site) report downloads — handled by the reconciliation app's CSV import
path instead.
"""
from __future__ import annotations

from django.conf import settings

from apps.providers.adapter import ProviderAdapter
from apps.providers.adapters.mock import MockProviderAdapter


class PayUAdapter(ProviderAdapter):
    code = "payu"
    capabilities = {
        "payments.create", "payments.fetch_status", "payments.confirm",
        "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
        # settlements.fetch deliberately NOT declared — PayU settlements come via reports.
        "payouts.create", "payouts.fetch_status",
    }
    supported_payment_methods = {"upi", "card", "netbanking", "emi"}

    def __init__(self, account, credentials):
        super().__init__(account, credentials)
        self._impl = MockProviderAdapter(account, credentials) if settings.PAYINFRAS.get("ALLOW_MOCK_PROVIDER", True) \
            else _PayULiveImpl(account, credentials)

    def create_payment(self, request):
        return self._impl.create_payment(request)

    def fetch_payment_status(self, provider_payment_id):
        return self._impl.fetch_payment_status(provider_payment_id)

    def confirm_payment(self, provider_payment_id, payment_method_data):
        return self._impl.confirm_payment(provider_payment_id, payment_method_data)

    def initiate_refund(self, request):
        return self._impl.initiate_refund(request)

    def fetch_refund_status(self, provider_refund_id):
        return self._impl.fetch_refund_status(provider_refund_id)

    def verify_webhook(self, payload, signature):
        return self._impl.verify_webhook(payload, signature)

    def create_payout(self, request):
        return self._impl.create_payout(request)

    def fetch_payout_status(self, provider_payout_id):
        return self._impl.fetch_payout_status(provider_payout_id)


class _PayULiveImpl:
    """Live PayU skeleton. Webhook uses a reversed-hash verification."""

    BASE_URL = "https://api.payu.in"

    def __init__(self, account, credentials):
        self.account = account
        self.merchant_key = credentials.get("merchant_key", "")
        self.merchant_salt = credentials.get("merchant_salt", "")

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        import hashlib
        expected = hashlib.sha512(payload + self.merchant_salt.encode()).hexdigest()
        return signature == expected
