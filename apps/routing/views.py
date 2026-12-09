"""Routing views — rules CRUD, simulate, decisions, performance."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.merchants.models import Merchant
from apps.organizations.models import Organization
from apps.payment_intents.models import PaymentIntent
from apps.permissions.api import require
from apps.routing.engine import record_decision, route

from .models import RoutingDecision, RoutingPerformance, RoutingRule
from .serializers import (RoutingDecisionSerializer, RoutingPerformanceSerializer,
                          RoutingRuleSerializer, SimulateRequestSerializer)


def _merchant_for_user(request, merchant_id):
    orgs = Organization.objects.filter(members__user=request.user)
    return get_object_or_404(Merchant, id=merchant_id, organization__in=orgs)


class RoutingRuleListCreateView(generics.ListCreateAPIView):
    serializer_class = RoutingRuleSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("routing.configure")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return RoutingRule.objects.filter(merchant__organization__in=orgs).distinct()

    def perform_create(self, serializer):
        merchant_id = self.request.data.get("merchant_id")
        merchant = _merchant_for_user(self.request, merchant_id)
        serializer.save(merchant=merchant)


class RoutingRuleDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = RoutingRuleSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("routing.configure")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return RoutingRule.objects.filter(merchant__organization__in=orgs).distinct()


class RoutingSimulateView(APIView):
    """POST /routing/simulate/ — dry-run routing for a hypothetical payment."""

    permission_classes = [IsAuthenticated, IsOrgMember, require("routing.simulate")]

    def post(self, request):
        ser = SimulateRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        merchant = _merchant_for_user(request, d["merchant_id"])
        intent = PaymentIntent(merchant=merchant, amount_minor=d["amount_minor"],
                               currency=d["currency"], payment_method=d.get("payment_method", ""),
                               reference="SIMULATE", idempotency_key="sim")
        outcome = route(intent)
        return Response({
            "selected_provider_account_id": str(outcome.provider_account.id) if outcome.provider_account else None,
            "selected_provider_code": outcome.provider_account.provider.code if outcome.provider_account else None,
            "reason": outcome.reason,
            "candidates_evaluated": outcome.candidates_evaluated,
        })


class RoutingDecisionListView(generics.ListAPIView):
    serializer_class = RoutingDecisionSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("routing.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return RoutingDecision.objects.filter(intent__merchant__organization__in=orgs).distinct()


class RoutingPerformanceListView(generics.ListAPIView):
    serializer_class = RoutingPerformanceSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("routing.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return RoutingPerformance.objects.filter(merchant__organization__in=orgs).distinct()
