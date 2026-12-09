"""Cashfree adapter — same skeleton pattern as Razorpay.

Cashfree supports payouts natively (Payouts API), so `payouts.create` is
declared here. Settlement fetch is via the Settlement Reconciliation API.
"""
from __future__ import annotations

from django.conf import settings

from apps.providers.adapter import ProviderAdapter
from apps.providers.adapters.mock import MockProviderAdapter


class CashfreeAdapter(ProviderAdapter):
    code = "cashfree"
    capabilities = {
        "payments.create", "payments.fetch_status", "payments.confirm",
        "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
        "settlements.fetch", "payouts.create", "payouts.fetch_status",
        "subscriptions.create",
    }
    supported_payment_methods = {"upi", "card", "netbanking", "wallet"}

    def __init__(self, account, credentials):
        super().__init__(account, credentials)
        self._impl = MockProviderAdapter(account, credentials) if settings.PAYINFRAS.get("ALLOW_MOCK_PROVIDER", True) \
            else _CashfreeLiveImpl(account, credentials)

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

    def create_payout(self, request):
        return self._impl.create_payout(request)

    def fetch_payout_status(self, provider_payout_id):
        return self._impl.fetch_payout_status(provider_payout_id)


class _CashfreeLiveImpl:
    """Live Cashfree skeleton — webhook signature uses HMAC-SHA256 of payload."""

    BASE_URL = "https://api.cashfree.com/pg"

    def __init__(self, account, credentials):
        self.account = account
        self.app_id = credentials.get("app_id", "")
        self.secret_key = credentials.get("secret_key", "")

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        import hmac
        import hashlib
        expected = hmac.new(self.account.webhook_secret.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)
