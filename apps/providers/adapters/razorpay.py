"""
Razorpay adapter.

This is a *reference implementation*: the operations describe how the real
Razorpay Web/mode API would be called, but the actual HTTP traffic is gated
behind `PAYINFRAS_MOCK_PROVIDER`. When mock mode is on, every call delegates
to the in-process mock adapter so the demo runs without real credentials.

Capability set is declared explicitly. Razorpay, for example, does not offer
a first-class payouts endpoint under the same key path, so `payouts.create`
is intentionally omitted — calling code must respect that, not pretend.
"""
from __future__ import annotations

from django.conf import settings

from apps.providers.adapter import ProviderAdapter
from apps.providers.adapters.mock import MockProviderAdapter


class RazorpayAdapter(ProviderAdapter):
    code = "razorpay"
    capabilities = {
        "payments.create", "payments.fetch_status", "payments.confirm",
        "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
        "settlements.fetch", "subscriptions.create",
        # payouts are intentionally not declared here.
    }
    supported_payment_methods = {"upi", "card", "netbanking", "wallet", "emi"}

    def __init__(self, account, credentials):
        super().__init__(account, credentials)
        self._impl = self._select_impl(account, credentials)

    def _select_impl(self, account, credentials):
        if settings.PAYINFRAS.get("ALLOW_MOCK_PROVIDER", True):
            return MockProviderAdapter(account, credentials)
        return _RazorpayLiveImpl(account, credentials)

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

    def fetch_settlements(self, since_date, until_date):
        return self._impl.fetch_settlements(since_date, until_date)


class _RazorpayLiveImpl:
    """
    Real Razorpay HTTP integration skeleton. Not exercised in the demo.

    Razorpay webhook signature: HMAC-SHA256(payload, webhook_secret), hex.
    The auth header for API requests is `Basic base64(key_id:key_secret)`.
    """

    BASE_URL = "https://api.razorpay.com/v1"

    def __init__(self, account, credentials):
        self.account = account
        self.key_id = credentials.get("key_id", "")
        self.key_secret = credentials.get("key_secret", "")

    def _auth(self):
        import base64
        token = base64.b64encode(f"{self.key_id}:{self.key_secret}".encode()).decode()
        return {"Authorization": f"Basic {token}", "Content-Type": "application/json"}

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        import hmac
        import hashlib
        expected = hmac.new(self.account.webhook_secret.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    # Other live operations would go here, implemented against self.BASE_URL
    # and returning the same dataclass shapes declared in adapter.py.
