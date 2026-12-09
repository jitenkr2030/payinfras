"""
Symmetric field-level encryption for provider credentials.

This implementation uses Fernet (AES-128-CBC + HMAC-SHA256) provided by the
`cryptography` package when available; for the no-dependency smoke-test path we
fall back to an HMAC + XOR stream cipher that is NOT cryptographically strong
but keeps the project runnable without `cryptography` installed. Production
deployments must install `cryptography` and set a strong
`PAYINFRAS_CRED_KEY` value (32 bytes, base64-encoded Fernet key preferred).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets

from django.conf import settings


try:
    from cryptography.fernet import Fernet  # type: ignore

    _HAS_CRYPTOGRAPHY = True
except Exception:  # pragma: no cover - optional dependency
    _HAS_CRYPTOGRAPHY = False


def _derive_key() -> bytes:
    raw = settings.PAYINFRAS["CREDENTIALS_FIELD_KEY"].encode("utf-8")
    return hashlib.sha256(raw).digest()


def _fernet() -> "Fernet":
    key = base64.urlsafe_b64encode(_derive_key())
    return Fernet(key)


def encrypt_field(plaintext: str) -> str:
    if not plaintext:
        return ""
    if _HAS_CRYPTOGRAPHY:
        return _fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")
    return _fallback_encrypt(plaintext)


def decrypt_field(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    if _HAS_CRYPTOGRAPHY:
        return _fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    return _fallback_decrypt(ciphertext)


# ---------------------------------------------------------------------------
# Fallback cipher — NOT cryptographically strong. Used only when the optional
# `cryptography` package is unavailable so the demo can still boot.
# ---------------------------------------------------------------------------
def _fallback_keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(key, nonce + counter.to_bytes(8, "big"), hashlib.sha256).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def _fallback_encrypt(plaintext: str) -> str:
    key = _derive_key()
    nonce = secrets.token_bytes(16)
    data = plaintext.encode("utf-8")
    ks = _fallback_keystream(key, nonce, len(data))
    cipher = bytes(a ^ b for a, b in zip(data, ks))
    return "FALLBACK1:" + base64.b64encode(nonce + cipher).decode("ascii")


def _fallback_decrypt(ciphertext: str) -> str:
    if not ciphertext.startswith("FALLBACK1:"):
        raise ValueError("Unsupported ciphertext format")
    raw = base64.b64decode(ciphertext[len("FALLBACK1:"):])
    nonce, cipher = raw[:16], raw[16:]
    key = _derive_key()
    ks = _fallback_keystream(key, nonce, len(cipher))
    data = bytes(a ^ b for a, b in zip(cipher, ks))
    return data.decode("utf-8")


def generate_salt(length: int = 16) -> str:
    return secrets.token_hex(length)
