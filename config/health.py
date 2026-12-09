"""Lightweight health-check view."""
from django.http import JsonResponse
from django.db import connections
from django.db.utils import OperationalError


def health_check(request):
    payload = {"status": "ok", "service": "payinfras-api", "version": "1.0"}
    try:
        connections["default"].cursor().execute("SELECT 1")
    except OperationalError:
        payload["status"] = "degraded"
        payload["db"] = "unavailable"
        return JsonResponse(payload, status=503)
    payload["db"] = "ok"
    return JsonResponse(payload)
