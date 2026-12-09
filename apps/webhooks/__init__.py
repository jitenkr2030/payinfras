"""
Webhooks app — outbound (merchant-facing) + inbound (provider-facing).

Outbound side: §7 webhook_endpoints + webhook_deliveries. PayInfras POSTs
signed webhooks to merchant endpoints, with retries, logs, and signatures.

Inbound side: providers POST signed webhook payloads to
`/webhooks/<provider_code>/<provider_account_id>/`. PayInfras verifies the
signature with the adapter, decodes the provider-specific payload, and
updates the matching Transaction + PaymentIntent.
"""
default_app_config = "apps.webhooks.apps.WebhooksConfig"
