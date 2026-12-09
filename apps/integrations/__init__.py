"""
Integrations app.

Holds cross-cutting integration concerns that are NOT in the core engine:
- per-merchant webhook URL endpoint registration (where PayInfras should
  POST outbound webhooks to for that merchant);
- API versioning of the outbound webhook payloads;
- provider-specific inbound webhook URL helper (used by inbound_urls.py).
"""
default_app_config = "apps.integrations.apps.IntegrationsConfig"
