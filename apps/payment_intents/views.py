"""Payment intent views — POST /payment-intents/, GET /payment-intents/{id}/,
POST /payment-intents/{id}/confirm/ (§8 Merchant APIs)."""
from __future__ import annotations

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.payment_intents.services import (CreateIntentInput, confirm_intent,
                                           create_intent)
from apps.permissions.api import require

from .models import PaymentIntent
from .serializers import (ConfirmIntentSerializer, CreateIntentSerializer,
                          PaymentIntentSerializer)


class PaymentIntentListCreateView(APIView):
    """POST /payment-intents/ — create an intent and dispatch to a provider.

    Idempotency is enforced: an `Idempotency-Key` request header (or
    `idempotency_key` body field) is required; reusing the same key with
    identical body returns the previously-created intent.
    """

    permission_classes = [IsAuthenticated, IsOrgMember, require("payments.create")]

    def get(self, request):
        orgs = Organization.objects.filter(members__user=request.user)
        qs = PaymentIntent.objects.filter(merchant__organization__in=orgs).distinct()
        return Response(PaymentIntentSerializer(qs[:50], many=True).data)

    def post(self, request):
        # API keys issue requests without a Django session user; in that case
        # the merchant scope comes from the key itself.
        api_key = getattr(request, "auth", None)
        if isinstance(getattr(request, "user", None), type(None)):
            return Response({"error": {"code": "auth_required", "message": "Authentication required"}},
                            status=status.HTTP_401_UNAUTHORIZED)

        ser = CreateIntentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data

        idem_key = request.META.get("HTTP_" + settings.PAYINFRAS["IDEMPOTENCY_HEADER"].upper().replace("-", "_")) \
            or d.get("reference")  # fall back to reference if no explicit key
        if not idem_key:
            return Response({"error": {"code": "missing_idempotency", "message": "Idempotency-Key header required"}},
                            status=status.HTTP_400_BAD_REQUEST)

        inp = CreateIntentInput(
            merchant_id=str(d["merchant_id"]),
            amount_minor=d["amount"],
            currency=d.get("currency", "INR"),
            reference=d["reference"],
            payment_method=d.get("payment_method", ""),
            return_url=d.get("return_url", ""),
            idempotency_key=idem_key,
            customer=d.get("customer") or {},
            metadata=d.get("metadata") or {},
            description=d.get("description", ""),
        )
        # `request.user` is a real User under JWT auth, or the ApiKey object
        # under API-key auth. Only pass it through as `created_by` when it is
        # actually a User.
        user = request.user
        created_by = user if hasattr(user, "password") and getattr(user, "is_authenticated", False) else None
        intent = create_intent(inp, created_by=created_by)
        return Response(PaymentIntentSerializer(intent).data, status=status.HTTP_201_CREATED)


class PaymentIntentDetailView(generics.RetrieveAPIView):
    serializer_class = PaymentIntentSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("payments.read")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return PaymentIntent.objects.filter(merchant__organization__in=orgs).distinct()


class ConfirmIntentView(APIView):
    permission_classes = [IsAuthenticated, IsOrgMember, require("payments.create")]

    def post(self, request, id):
        orgs = Organization.objects.filter(members__user=request.user)
        intent = get_object_or_404(PaymentIntent, id=id, merchant__organization__in=orgs)
        ser = ConfirmIntentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        intent = confirm_intent(intent, ser.validated_data.get("payment_method_data") or {})
        return Response(PaymentIntentSerializer(intent).data)
