"""
Payment Intents app — the central payment engine.

Implements §7's `payment_intents` table, the `PaymentIntent` model (the
blueprint's starting model), the unified payment lifecycle (§10),
idempotency protection, transaction state management, provider selection via
the routing engine, and the POST /payment-intents/ + confirm endpoints from §8.
"""
default_app_config = "apps.payment_intents.apps.PaymentIntentsConfig"
