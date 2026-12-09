"""Integration views."""
import secrets

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization

from .models import ProviderApiVersion, WebhookEndpoint
from .serializers import ProviderApiVersionSerializer, WebhookEndpointSerializer


class WebhookEndpointListCreateView(generics.ListCreateAPIView):
    serializer_class = WebhookEndpointSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return WebhookEndpoint.objects.filter(merchant__organization__in=orgs).distinct()

    def perform_create(self, serializer):
        serializer.save(secret=secrets.token_hex(32))


class WebhookEndpointDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = WebhookEndpointSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return WebhookEndpoint.objects.filter(merchant__organization__in=orgs).distinct()


class ProviderApiVersionListCreateView(generics.ListCreateAPIView):
    serializer_class = ProviderApiVersionSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return ProviderApiVersion.objects.filter(merchant__organization__in=orgs).distinct()
