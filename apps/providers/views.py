"""Provider views: catalog, connect, test, update, delete.

Matches the provider management API table in §8:
    POST   /v1/providers/connect/
    GET    /v1/providers/
    GET    /v1/providers/{id}/
    POST   /v1/providers/{id}/test/
    PATCH  /v1/providers/{id}/
    DELETE /v1/providers/{id}/
"""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.merchants.models import Merchant
from apps.organizations.models import Organization
from apps.permissions.api import require
from apps.providers.models import Provider, ProviderAccount
from apps.providers.registry import list_adapters
from apps.providers.serializers import (
    ConnectProviderSerializer, ProviderAccountSerializer, ProviderSerializer,
)
from apps.providers.services import connect_provider_account, test_provider_account


def _merchant_for_user(request, merchant_id):
    orgs = Organization.objects.filter(members__user=request.user)
    return get_object_or_404(Merchant, id=merchant_id, organization__in=orgs)


class ProviderCatalogView(APIView):
    """GET /providers/catalog/ — list of supported providers + adapter metadata."""

    permission_classes = [IsAuthenticated, IsOrgMember]

    def get(self, request):
        providers = Provider.objects.filter(is_active=True).order_by("display_name")
        return Response({
            "providers": ProviderSerializer(providers, many=True).data,
            "adapters": list_adapters(),
        })


class ConnectProviderView(APIView):
    """POST /providers/connect/ — register a provider account + encrypted creds."""

    permission_classes = [IsAuthenticated, IsOrgMember, require("providers.connect")]

    def post(self, request):
        serializer = ConnectProviderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        merchant_id = request.data.get("merchant_id")
        if not merchant_id:
            return Response({"error": {"code": "missing_merchant", "message": "merchant_id required"}},
                            status=status.HTTP_400_BAD_REQUEST)
        merchant = _merchant_for_user(request, merchant_id)
        creds = {c["name"]: c["value"] for c in data["credentials"]}
        result = connect_provider_account(
            merchant, data["provider_code"],
            environment=data["environment"], label=data["label"],
            credentials=creds, merchant_reference=data.get("merchant_reference", ""),
            webhook_secret=data.get("webhook_secret"),
        )
        if not result.ok:
            return Response({"error": {"code": "connect_failed", "message": result.message}},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response(ProviderAccountSerializer(result.provider_account).data,
                        status=status.HTTP_201_CREATED)


class ProviderAccountListView(generics.ListAPIView):
    serializer_class = ProviderAccountSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("providers.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return ProviderAccount.objects.filter(merchant__organization__in=orgs).distinct()


class ProviderAccountDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProviderAccountSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("providers.update")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return ProviderAccount.objects.filter(merchant__organization__in=orgs).distinct()


class TestProviderAccountView(APIView):
    """POST /providers/{id}/test/ — verify connectivity."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("providers.update")]

    def post(self, request, id):
        orgs = Organization.objects.filter(members__user=request.user)
        account = get_object_or_404(ProviderAccount, id=id, merchant__organization__in=orgs)
        result = test_provider_account(account)
        return Response({"ok": result.ok, "message": result.message,
                         "account": ProviderAccountSerializer(account).data})
