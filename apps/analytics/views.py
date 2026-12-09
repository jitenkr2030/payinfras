"""Analytics views — merchant overview + provider performance + timeseries."""
from __future__ import annotations

from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.merchants.models import Merchant
from apps.organizations.models import Organization
from apps.payment_intents.models import PaymentIntent
from apps.transactions.models import Transaction


class MerchantOverviewView(APIView):
    """Dashboard tiles — total transactions, volume, success rate, failures.

    Mirrors the demo dashboard concept in §5 of the blueprint:
        MERCHANT OVERVIEW · LAST 30 DAYS
        Total transactions / Payment volume / Success rate / Failed transactions
    """

    permission_classes = [IsAuthenticated, IsOrgMember]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        merchant_id = request.query_params.get("merchant_id")
        orgs = Organization.objects.filter(members__user=request.user)
        merchant = Merchant.objects.filter(id=merchant_id, organization__in=orgs).first() if merchant_id \
            else Merchant.objects.filter(organization__in=orgs).first()
        if not merchant:
            return Response({"error": {"code": "not_found", "message": "no merchant in scope"}}, status=404)

        cutoff = timezone.now() - timedelta(days=days)
        intents = PaymentIntent.objects.filter(merchant=merchant, created_at__gte=cutoff)
        total_count = intents.count()
        succeeded = intents.filter(status=PaymentIntent.Status.SUCCEEDED).count()
        failed = intents.filter(status=PaymentIntent.Status.FAILED).count()
        volume = sum(i.amount_minor for i in intents.filter(status=PaymentIntent.Status.SUCCEEDED))
        success_rate = round(succeeded / total_count * 100, 2) if total_count else 0.0

        return Response({
            "merchant_id": str(merchant.id),
            "merchant_name": merchant.name,
            "merchant_code": merchant.merchant_code,
            "period_days": days,
            "total_transactions": total_count,
            "payment_volume_minor": volume,
            "payment_volume_display": _format_money(volume, merchant.default_currency),
            "success_rate": success_rate,
            "failed_transactions": failed,
        })


class ProviderPerformanceView(APIView):
    """Provider-by-provider success rate, count, volume."""

    permission_classes = [IsAuthenticated, IsOrgMember]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        merchant_id = request.query_params.get("merchant_id")
        orgs = Organization.objects.filter(members__user=request.user)
        merchant = Merchant.objects.filter(id=merchant_id, organization__in=orgs).first() if merchant_id \
            else Merchant.objects.filter(organization__in=orgs).first()
        if not merchant:
            return Response({"error": {"code": "not_found", "message": "no merchant in scope"}}, status=404)

        cutoff = timezone.now() - timedelta(days=days)
        rows = (
            Transaction.objects
            .filter(intent__merchant=merchant, created_at__gte=cutoff)
            .values("provider_account__provider__code", "provider_account__provider__display_name")
            .annotate(total=Count("id"),
                      succeeded=Count("id", filter=Q(status=Transaction.Status.SUCCEEDED)),
                      failed=Count("id", filter=Q(status=Transaction.Status.FAILED)),
                      volume=Sum("amount_minor", filter=Q(status=Transaction.Status.SUCCEEDED)))
        )
        results = []
        for row in rows:
            success_rate = round(row["succeeded"] / row["total"] * 100, 2) if row["total"] else 0.0
            results.append({
                "provider_code": row["provider_account__provider__code"],
                "provider_display_name": row["provider_account__provider__display_name"],
                "total": row["total"],
                "succeeded": row["succeeded"],
                "failed": row["failed"],
                "volume_minor": row["volume"] or 0,
                "success_rate": success_rate,
            })
        return Response({"providers": results})


class TimeseriesView(APIView):
    """Daily volume + count for the merchant dashboard chart."""

    permission_classes = [IsAuthenticated, IsOrgMember]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        merchant_id = request.query_params.get("merchant_id")
        orgs = Organization.objects.filter(members__user=request.user)
        merchant = Merchant.objects.filter(id=merchant_id, organization__in=orgs).first() if merchant_id \
            else Merchant.objects.filter(organization__in=orgs).first()
        if not merchant:
            return Response({"error": {"code": "not_found", "message": "no merchant in scope"}}, status=404)

        cutoff = timezone.now() - timedelta(days=days)
        # Build a per-day dict so the series is dense (zero on quiet days).
        buckets: dict[str, dict] = {}
        d = (timezone.now() - timedelta(days=days)).date()
        end = timezone.now().date()
        while d <= end:
            buckets[d.isoformat()] = {"date": d.isoformat(), "count": 0, "volume_minor": 0}
            d += timedelta(days=1)
        for intent in PaymentIntent.objects.filter(merchant=merchant, created_at__gte=cutoff):
            key = intent.created_at.date().isoformat()
            if key in buckets:
                buckets[key]["count"] += 1
                if intent.status == PaymentIntent.Status.SUCCEEDED:
                    buckets[key]["volume_minor"] += intent.amount_minor
        return Response({"series": list(buckets.values())})


def _format_money(amount_minor, currency):
    from shared.money import format_money
    return format_money(amount_minor, currency)
