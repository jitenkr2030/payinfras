"""Organizations views."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.identity.permissions import IsMerchantOwnerOrPlatformAdmin, IsOrgMember
from apps.organizations.models import Organization, OrganizationMember

from .serializers import OrganizationMemberSerializer, OrganizationSerializer


class OrganizationListCreateView(generics.ListCreateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Organization.objects.filter(members__user=self.request.user).distinct()

    def perform_create(self, serializer):
        org = serializer.save(created_by=self.request.user)
        OrganizationMember.objects.create(
            organization=org,
            user=self.request.user,
            role="merchant_owner",
        )


class OrganizationDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]
    lookup_field = "id"

    def get_queryset(self):
        return Organization.objects.all()


class MemberListView(generics.ListCreateAPIView):
    serializer_class = OrganizationMemberSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        org = get_object_or_404(Organization, id=self.kwargs["org_id"])
        return OrganizationMember.objects.filter(organization=org)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["organization"] = get_object_or_404(Organization, id=self.kwargs["org_id"])
        return ctx

    def create(self, request, *args, **kwargs):
        org = get_object_or_404(Organization, id=kwargs["org_id"])
        # Require owner role to invite.
        member = OrganizationMember.objects.filter(organization=org, user=request.user).first()
        if not (request.user.is_platform_admin or (member and member.role == "merchant_owner")):
            return Response({"error": {"code": "permission_denied", "message": "Only owners can invite"}},
                            status=status.HTTP_403_FORBIDDEN)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MemberDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OrganizationMemberSerializer
    permission_classes = [IsAuthenticated, IsMerchantOwnerOrPlatformAdmin]

    def get_queryset(self):
        return OrganizationMember.objects.all()
