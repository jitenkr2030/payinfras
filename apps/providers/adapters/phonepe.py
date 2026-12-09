"""PhonePe PG adapter skeleton. PhonePe PG supports the full set."""
from __future__ import annotations

from django.conf import settings

from apps.providers.adapter import ProviderAdapter
from apps.providers.adapters.mock import MockProviderAdapter


class PhonePeAdapter(ProviderAdapter):
    code = "phonepe"
    capabilities = {
        "payments.create", "payments.fetch_status", "payments.confirm",
        "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
        "settlements.fetch", "payouts.create", "payouts.fetch_status",
    }
    supported_payment_methods = {"upi", "card", "netbanking"}

    def __init__(self, account, credentials):
        super().__init__(account, credentials)
        self._impl = MockProviderAdapter(account, credentials) if settings.PAYINFRAS.get("ALLOW_MOCK_PROVIDER", True) \
            else _PhonePeLiveImpl(account, credentials)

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


class _PhonePeLiveImpl:
    """PhonePe PG live skeleton. Webhook signature is base64 SHA256."""

    BASE_URL = "https://api.phonepe.com/apis/hermes"

    def __init__(self, account, credentials):
        self.account = account
        self.merchant_id = credentials.get("merchant_id", "")
        self.salt_key = credentials.get("salt_key", "")
        self.salt_index = credentials.get("salt_index", 1)

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        import base64
        import hashlib
        digest = base64.b64encode(hashlib.sha256(payload + self.salt_key.encode()).digest()).decode()
        expected = f"{digest}##{self.salt_index}"
        return signature == expected
