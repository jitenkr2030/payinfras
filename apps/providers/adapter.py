"""
Provider adapter interface — the abstract contract every provider must
implement. This is the explicit boundary the blueprint demands in §6:

    Payment Engine
          |
    Provider Interface
          |
          ├── Razorpay Adapter
          ├── Cashfree Adapter
          ├── PayU Adapter
          ├── PhonePe Adapter
          └── Future Provider Adapters

Each adapter implements common operations such as:
- Create payment.
- Fetch payment status.
- Initiate refund.
- Fetch refund status.
- Verify webhook.
- Fetch settlement data.

The actual capabilities vary by provider, so unsupported operations must be
explicitly identified rather than pretending every provider supports
everything. That is enforced here by `capabilities` and `UnsupportedOperation`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from shared.exceptions import ProviderError, ProviderUnavailableError


CAPABILITIES = (
    "payments.create",
    "payments.fetch_status",
    "payments.confirm",
    "refunds.initiate",
    "refunds.fetch_status",
    "webhooks.verify",
    "settlements.fetch",
    "payouts.create",
    "payouts.fetch_status",
    "subscriptions.create",
)


class UnsupportedOperation(ProviderError):
    """Raised when an adapter is asked to do something it explicitly cannot do."""

    default_code = "unsupported_operation"
    default_status = 501


@dataclass
class CreatePaymentRequest:
    amount_minor: int
    currency: str
    reference: str
    payment_method: str
    return_url: Optional[str] = None
    customer: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)


@dataclass
class PaymentResponse:
    provider_payment_id: str
    status: str
    auth_url: Optional[str] = None
    raw: dict = field(default_factory=dict)


@dataclass
class RefundRequest:
    provider_payment_id: str
    amount_minor: int
    currency: str
    reference: str
    reason: str = ""


@dataclass
class RefundResponse:
    provider_refund_id: str
    status: str
    amount_minor: int
    currency: str
    raw: dict = field(default_factory=dict)


@dataclass
class SettlementRecord:
    provider_settlement_id: str
    amount_minor: int
    currency: str
    settled_at: str
    utr: Optional[str] = None
    fees_minor: int = 0
    tax_minor: int = 0
    raw: dict = field(default_factory=dict)


@dataclass
class PayoutRequest:
    amount_minor: int
    currency: str
    reference: str
    beneficiary: dict
    purpose: str = "payout"


@dataclass
class PayoutResponse:
    provider_payout_id: str
    status: str
    raw: dict = field(default_factory=dict)


class ProviderAdapter:
    """
    Abstract contract. Concrete adapters override the operations they
    support and declare their capability set.

    The central transaction engine NEVER calls provider-specific code
    directly; it always goes through this interface, dispatching by the
    `code` registered with the registry.
    """

    code: str = ""
    capabilities: set[str] = set()
    supported_payment_methods: set[str] = set()

    # -- construction -----------------------------------------------------
    def __init__(self, account, credentials: dict[str, str]):
        self.account = account
        self.credentials = credentials

    # -- capability gate -------------------------------------------------
    def _require(self, capability: str) -> None:
        if capability not in self.capabilities:
            raise UnsupportedOperation(
                f"Provider '{self.code}' does not support '{capability}'",
                code="unsupported_operation",
            )

    # -- operations ------------------------------------------------------
    def create_payment(self, request: CreatePaymentRequest) -> PaymentResponse:
        self._require("payments.create")
        raise NotImplementedError

    def fetch_payment_status(self, provider_payment_id: str) -> PaymentResponse:
        self._require("payments.fetch_status")
        raise NotImplementedError

    def confirm_payment(self, provider_payment_id: str, payment_method_data: dict) -> PaymentResponse:
        self._require("payments.confirm")
        raise NotImplementedError

    def initiate_refund(self, request: RefundRequest) -> RefundResponse:
        self._require("refunds.initiate")
        raise NotImplementedError

    def fetch_refund_status(self, provider_refund_id: str) -> RefundResponse:
        self._require("refunds.fetch_status")
        raise NotImplementedError

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        self._require("webhooks.verify")
        raise NotImplementedError

    def fetch_settlements(self, since_date: str, until_date: str) -> list[SettlementRecord]:
        self._require("settlements.fetch")
        raise NotImplementedError

    def create_payout(self, request: PayoutRequest) -> PayoutResponse:
        self._require("payouts.create")
        raise NotImplementedError

    def fetch_payout_status(self, provider_payout_id: str) -> PayoutResponse:
        self._require("payouts.fetch_status")
        raise NotImplementedError
