"""
Adapter registry — single dispatch point.

The central payment engine looks up adapters *only* by provider `code`, so
that no provider-specific logic ever leaks into the engine. Registering a
new provider is a one-line change here.
"""
from __future__ import annotations

from apps.providers.adapter import ProviderAdapter
from apps.providers.adapters import (
    CashfreeAdapter, MockProviderAdapter, PayUAdapter, PhonePeAdapter, RazorpayAdapter,
)


_REGISTRY: dict[str, type[ProviderAdapter]] = {
    "razorpay": RazorpayAdapter,
    "cashfree": CashfreeAdapter,
    "payu": PayUAdapter,
    "phonepe": PhonePeAdapter,
    "mock": MockProviderAdapter,
}


def get_adapter_class(provider_code: str) -> type[ProviderAdapter]:
    try:
        return _REGISTRY[provider_code]
    except KeyError as exc:
        raise KeyError(f"Unknown provider code: {provider_code}") from exc


def list_adapters() -> list[dict]:
    return [
        {"code": code, "class": cls.__name__, "capabilities": sorted(cls.capabilities),
         "supported_payment_methods": sorted(cls.supported_payment_methods)}
        for code, cls in _REGISTRY.items()
    ]


def register_adapter(code: str, cls: type[ProviderAdapter]) -> None:
    _REGISTRY[code] = cls


def build_adapter(provider_account) -> ProviderAdapter:
    """Construct a live adapter instance for a `ProviderAccount` row."""
    cls = get_adapter_class(provider_account.provider.code)
    creds = {c.name: c.get_value() for c in provider_account.credentials.all()}
    return cls(provider_account, creds)
