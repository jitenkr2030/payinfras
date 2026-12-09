"""Merchant views."""
from __future__ import annotations

import secrets

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization, OrganizationMember

from .models import Merchant
from .serializers import MerchantSerializer


def _generate_merchant_code() -> str:
    return "PI" + secrets.token_hex(6).upper()


class MerchantListCreateView(generics.ListCreateAPIView):
    serializer_class = MerchantSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Merchant.objects.filter(organization__in=orgs).distinct()

    def perform_create(self, serializer):
        org_id = self.request.data.get("organization")
        org = Organization.objects.filter(id=org_id, members__user=self.request.user).first()
        if not org:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Not a member of the target organization")
        merchant = serializer.save(
            organization=org,
            merchant_code=_generate_merchant_code(),
            webhook_secret=secrets.token_hex(32),
            verification_status=Merchant.VerificationStatus.ACTIVE,
        )
        return merchant


class MerchantDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = MerchantSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Merchant.objects.filter(organization__in=orgs).distinct()
