"""Subscriptions serializers + views + urls."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization

from .models import Subscription


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = ["id", "merchant", "customer", "amount_minor", "currency",
                  "interval", "interval_count", "status",
                  "current_period_start", "current_period_end", "next_billing_at",
                  "created_at", "updated_at"]
        read_only_fields = ["id", "current_period_start", "current_period_end",
                            "next_billing_at", "created_at", "updated_at"]


class SubscriptionListView(generics.ListCreateAPIView):
    serializer_class = SubscriptionSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Subscription.objects.filter(merchant__organization__in=orgs).distinct()


class SubscriptionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SubscriptionSerializer
    permission_classes = [IsAuthenticated, IsOrgMember]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Subscription.objects.filter(merchant__organization__in=orgs).distinct()
