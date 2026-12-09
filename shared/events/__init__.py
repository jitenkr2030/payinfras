"""
Internal event bus for the platform.

A very small in-process pub/sub so that apps can publish domain events
(payment.succeeded, refund.failed, ...) without taking a hard dependency on
Celery or RabbitMQ in the demo environment. Each event is recorded immutably
in `transaction_events` / `audit_logs` for traceability.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from typing import Callable

logger = logging.getLogger(__name__)


EventHandler = Callable[[dict], None]
_handlers: dict[str, list[EventHandler]] = defaultdict(list)


def subscribe(event_type: str, handler: EventHandler) -> None:
    _handlers[event_type].append(handler)


def publish(event_type: str, payload: dict) -> None:
    logger.info("event.publish type=%s payload_keys=%s", event_type, list(payload.keys()))
    for handler in _handlers.get(event_type, []):
        try:
            handler(payload)
        except Exception:  # pragma: no cover - defensive
            logger.exception("event.handler failed type=%s", event_type)


def reset() -> None:
    _handlers.clear()
