"""Providers app.

Implements the architecture principle from §6 of the blueprint:
"Never allow Razorpay-specific logic to enter the central transaction
engine." Instead, an explicit `ProviderAdapter` interface defines the
common operations every provider supports, and concrete adapters
implement the interface per provider. Unsupported operations are
explicitly flagged, not silently faked.
"""
default_app_config = "apps.providers.apps.ProvidersConfig"
