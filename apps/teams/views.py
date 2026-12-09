"""Team views."""
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization

from .models import Team, TeamMembership
from .serializers import TeamMembershipSerializer, TeamSerializer


class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Team.objects.filter(organization__in=orgs).distinct()

    def perform_create(self, serializer):
        org_id = self.request.data.get("organization")
        org = get_object_or_404(Organization, id=org_id)
        serializer.save(organization=org)


class TeamDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TeamSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Team.objects.filter(organization__in=orgs).distinct()
