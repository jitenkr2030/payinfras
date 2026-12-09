"""Risk serializers + views + urls."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization

from .models import RiskAlert, RiskRule


class RiskRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskRule
        fields = ["id", "merchant", "name", "kind", "config", "action", "is_active", "created_at"]
        read_only_fields = ["id", "merchant", "created_at"]


class RiskAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskAlert
        fields = ["id", "merchant", "rule", "subject", "severity", "message",
                  "payload", "resolved", "created_at"]
        read_only_fields = ["id", "merchant", "payload", "created_at"]


class RiskRuleListView(generics.ListCreateAPIView):
    serializer_class = RiskRuleSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return RiskRule.objects.filter(merchant__organization__in=orgs).distinct()


class RiskAlertListView(generics.ListAPIView):
    serializer_class = RiskAlertSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return RiskAlert.objects.filter(merchant__organization__in=orgs).distinct()
