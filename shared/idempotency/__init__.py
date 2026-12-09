"""
Idempotency protection for write operations.

A request with the same (scope, idempotency_key) that has already been
processed must return the cached response body and status instead of
re-running the operation. This mirrors the contract described in the
blueprint (§10 transaction lifecycle, §11 security requirements).
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class IdempotencyRecord:
    key: str
    scope: str
    status_code: int
    response_body: Any
    request_hash: str
    request_params: dict


class IdempotencyConflict(Exception):
    """Raised when the same idempotency key is reused with different params."""

    def __init__(self, key: str, message: str = "Idempotency key reused with different request parameters"):
        self.key = key
        self.message = message
        super().__init__(message)


class IdempotencyStore:
    """In-memory store. Swappable with a Redis/PostgreSQL-backed store."""

    def __init__(self) -> None:
        self._records: dict[tuple[str, str], IdempotencyRecord] = {}

    def get(self, scope: str, key: str) -> Optional[IdempotencyRecord]:
        return self._records.get((scope, key))

    def save(self, scope: str, key: str, request_params: dict, request_hash: str,
             status_code: int, response_body: Any) -> IdempotencyRecord:
        existing = self.get(scope, key)
        if existing is not None:
            if existing.request_hash != request_hash:
                raise IdempotencyConflict(key)
            return existing
        record = IdempotencyRecord(
            key=key,
            scope=scope,
            status_code=status_code,
            response_body=response_body,
            request_hash=request_hash,
            request_params=request_params,
        )
        self._records[(scope, key)] = record
        return record

    def clear(self) -> None:
        self._records.clear()


_store = IdempotencyStore()


def get_store() -> IdempotencyStore:
    return _store


def hash_params(params: dict) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(params, sort_keys=True, default=str)).hex
