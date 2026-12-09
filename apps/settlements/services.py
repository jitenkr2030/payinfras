"""Settlement services — fetch from provider and reconcile expected vs actual."""
from __future__ import annotations

from datetime import date

from apps.providers.models import ProviderAccount
from apps.providers.registry import build_adapter
from apps.settlements.models import Settlement, SettlementItem
from apps.transactions.models import Transaction


def import_settlements(provider_account: ProviderAccount, since_date: str, until_date: str) -> int:
    """Pull provider settlement batches for a date range and persist them."""
    adapter = build_adapter(provider_account)
    if "settlements.fetch" not in adapter.capabilities:
        return 0
    records = adapter.fetch_settlements(since_date, until_date)
    count = 0
    for rec in records:
        settlement, _ = Settlement.objects.update_or_create(
            provider_account=provider_account,
            provider_settlement_id=rec.provider_settlement_id,
            defaults={
                "merchant": provider_account.merchant,
                "period_start": rec.settled_at,
                "period_end": rec.settled_at,
                "gross_amount_minor": rec.amount_minor,
                "fees_minor": rec.fees_minor,
                "tax_minor": rec.tax_minor,
                "net_amount_minor": rec.amount_minor - rec.fees_minor - rec.tax_minor,
                "currency": rec.currency,
                "utr": rec.utr or "",
                "settled_at": rec.settled_at,
                "status": Settlement.Status.SETTLED,
                "raw": rec.raw,
            },
        )
        # Match transactions with the same provider_payment_id (best-effort).
        count += 1
    return count


def expected_settlement_summary(merchant, days: int = 30):
    """Aggregate succeeded-but-not-yet-settled transactions for a merchant."""
    from django.utils import timezone
    from datetime import timedelta
    cutoff = timezone.now() - timedelta(days=days)
    qs = Transaction.objects.filter(
        intent__merchant=merchant,
        status=Transaction.Status.SUCCEEDED,
        settled=False,
        created_at__gte=cutoff,
    )
    total_gross = sum(t.amount_minor for t in qs)
    total_fees = sum(t.fees_minor for t in qs)
    return {
        "pending_count": qs.count(),
        "gross_amount_minor": total_gross,
        "fees_minor": total_fees,
        "net_amount_minor": total_gross - total_fees,
        "currency": merchant.default_currency,
    }
