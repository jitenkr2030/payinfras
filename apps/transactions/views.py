"""Transaction serializers + views + urls."""
from __future__ import annotations

from rest_framework import filters, serializers, generics
from rest_framework.permissions import IsAuthenticated

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require
from apps.transactions.models import Transaction, TransactionEvent

from apps.payment_intents.serializers import TransactionEventSerializer


class TransactionListSerializer(serializers.ModelSerializer):
    provider_code = serializers.CharField(source="provider_account.provider.code", read_only=True)
    intent_reference = serializers.CharField(source="intent.reference", read_only=True)

    class Meta:
        model = Transaction
        fields = [
            "id", "intent", "intent_reference", "provider_account", "provider_code",
            "provider_payment_id", "amount_minor", "currency", "payment_method",
            "status", "auth_url", "failure_code", "failure_message",
            "fees_minor", "tax_minor", "settled", "created_at", "updated_at",
        ]


class TransactionDetailSerializer(TransactionListSerializer):
    events = TransactionEventSerializer(many=True, read_only=True, source="events")

    class Meta(TransactionListSerializer.Meta):
        fields = TransactionListSerializer.Meta.fields + ["events", "provider_response"]


class TransactionListView(generics.ListAPIView):
    serializer_class = TransactionListSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("transactions.read")]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["provider_payment_id", "intent__reference"]
    ordering_fields = ["created_at", "updated_at"]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Transaction.objects.filter(provider_account__merchant__organization__in=orgs).distinct()


class TransactionDetailView(generics.RetrieveAPIView):
    serializer_class = TransactionDetailSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("transactions.read")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return Transaction.objects.filter(provider_account__merchant__organization__in=orgs).distinct()
