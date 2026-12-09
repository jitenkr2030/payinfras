"""
Authentication backends for PayInfras.

Two authentication classes are wired up in settings:

1. JWTAuthentication  — HS256 stateless tokens issued by /api/v1/auth/login
   and refreshed via /api/v1/auth/refresh. Implemented without PyJWT to keep
   the dependency surface small; the wire format is a standard JWT
   (header.payload.signature), and the algorithm is HMAC-SHA256.

2. APIKeyAuthentication — bearer tokens issued by the developer portal.
   Looked up in `developer_portal.ApiKey`, scoped to a specific merchant.

These cover the "API security" and "Authentication" rows of §11 Security
requirements of the blueprint.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions

User = get_user_model()


# ---------------------------------------------------------------------------
# JWT — minimal HS256 implementation (standard JWT wire format).
# ---------------------------------------------------------------------------
def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


def _secret() -> bytes:
    return settings.SECRET_KEY.encode("utf-8")


def jwt_encode(payload: dict, ttl_seconds: int = 3600) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    body = {
        **payload,
        "iat": now,
        "exp": now + ttl_seconds,
        "jti": uuid.uuid4().hex,
    }
    h = _b64(json.dumps(header, separators=(",", ":")).encode())
    p = _b64(json.dumps(body, separators=(",", ":")).encode())
    signing_input = f"{h}.{p}".encode()
    sig = hmac.new(_secret(), signing_input, hashlib.sha256).digest()
    return f"{h}.{p}.{_b64(sig)}"


def jwt_decode(token: str) -> dict:
    try:
        h_b64, p_b64, sig_b64 = token.split(".")
    except ValueError as exc:
        raise exceptions.AuthenticationFailed("Malformed token") from exc
    signing_input = f"{h_b64}.{p_b64}".encode()
    expected = hmac.new(_secret(), signing_input, hashlib.sha256).digest()
    try:
        given = _b64_decode(sig_b64)
    except Exception as exc:
        raise exceptions.AuthenticationFailed("Malformed signature") from exc
    if not hmac.compare_digest(expected, given):
        raise exceptions.AuthenticationFailed("Invalid signature")
    try:
        payload = json.loads(_b64_decode(p_b64))
    except Exception as exc:
        raise exceptions.AuthenticationFailed("Malformed payload") from exc
    if payload.get("exp", 0) < int(time.time()):
        raise exceptions.AuthenticationFailed("Token expired")
    return payload


class JWTAuthentication(authentication.BaseAuthentication):
    """DRF authentication class accepting `Authorization: Bearer <jwt>`.

    Returns None (fall-through) for tokens that look like PayInfras API
    keys so the APIKeyAuthentication class can handle them. Only tokens that
    are NOT API keys AND fail to decode raise an AuthenticationFailed.
    """

    keyword = "Bearer"
    API_KEY_PREFIXES = ("pi_live_", "pi_test_")

    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header.startswith(f"{self.keyword} "):
            return None
        token = header[len(self.keyword) + 1:].strip()
        # Fall through to API key auth if the token looks like an API key.
        if token.startswith(self.API_KEY_PREFIXES):
            return None
        try:
            payload = jwt_decode(token)
        except exceptions.AuthenticationFailed as exc:
            raise exc
        if payload.get("type") != "access":
            raise exceptions.AuthenticationFailed("Not an access token")
        try:
            user = User.objects.get(pk=payload["sub"])
        except (User.DoesNotExist, KeyError):
            raise exceptions.AuthenticationFailed("User not found")
        return (user, {"token": payload})

    def authenticate_header(self, request):
        return self.keyword


# ---------------------------------------------------------------------------
# API-key authentication — `Authorization: Bearer <api_key>`.
# ---------------------------------------------------------------------------
class APIKeyAuthentication(authentication.BaseAuthentication):
    """DRF authentication class accepting a merchant API key as a bearer token.

    A bearer token is treated as an API key when it starts with the configured
    prefix (`pi_live_` / `pi_test_`). Otherwise it falls through to JWT.
    """

    keyword = "Bearer"
    API_KEY_PREFIXES = ("pi_live_", "pi_test_")

    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header.startswith(f"{self.keyword} "):
            return None
        token = header[len(self.keyword) + 1:].strip()
        if not token.startswith(self.API_KEY_PREFIXES):
            return None
        # Imported lazily to avoid circular imports at module load time.
        from apps.developer_portal.models import ApiKey
        key_obj = ApiKey.objects.filter(key=token, is_active=True).first()
        if not key_obj:
            raise exceptions.AuthenticationFailed("Invalid API key")
        if key_obj.is_expired():
            raise exceptions.AuthenticationFailed("API key expired")
        if key_obj.is_rate_limited():
            raise exceptions.AuthenticationFailed("API key rate limited")
        key_obj.record_use()
        # Attach a synthetic user-like principal carrying the merchant scope.
        return (key_obj, {"merchant": key_obj.merchant_id, "api_key": key_obj})

    def authenticate_header(self, request):
        return self.keyword


# ---------------------------------------------------------------------------
# Combined resolver used by DRF defaults — accept either JWT or API key.
# ---------------------------------------------------------------------------
class AnyTokenAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        for backend in (JWTAuthentication(), APIKeyAuthentication()):
            result = backend.authenticate(request)
            if result is not None:
                return result
        return None
