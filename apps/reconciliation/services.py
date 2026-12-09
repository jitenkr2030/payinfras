"""Reconciliation services — run matching + discrepancy detection."""
from __future__ import annotations

from datetime import date
from django.utils import timezone

from apps.reconciliation.models import (BankStatement, ReconciliationMatch,
                                         ReconciliationRun)
from apps.settlements.models import Settlement, SettlementItem
from apps.transactions.models import Transaction


def run_reconciliation(merchant, period_start: date, period_end: date) -> ReconciliationRun:
    run = ReconciliationRun.objects.create(
        merchant=merchant, period_start=period_start, period_end=period_end,
        status=ReconciliationRun.Status.RUNNING, started_at=timezone.now(),
    )

    # 1. Match succeeded transactions against settlement items (by provider_payment_id).
    txs = Transaction.objects.filter(
        intent__merchant=merchant,
        status=Transaction.Status.SUCCEEDED,
        created_at__date__gte=period_start,
        created_at__date__lte=period_end,
    )
    items_by_pmt = {i.provider_payment_id: i for i in
                    SettlementItem.objects.filter(settlement__merchant=merchant,
                                                  settlement__period_end__gte=period_start,
                                                  settlement__period_start__lte=period_end)
                    if i.provider_payment_id}
    total_expected = 0
    total_matched = 0
    discrepancies = 0
    for tx in txs:
        total_expected += 1
        item = items_by_pmt.get(tx.provider_payment_id)
        expected_minor = tx.amount_minor
        actual_minor = item.amount_minor if item else 0
        is_matched = bool(item) and actual_minor == expected_minor
        disc = actual_minor - expected_minor
        if is_matched:
            total_matched += 1
        else:
            discrepancies += abs(disc)
        ReconciliationMatch.objects.create(
            run=run, match_type=ReconciliationMatch.MatchType.TRANSACTION_SETTLEMENT,
            transaction=tx, settlement=getattr(item, "settlement", None),
            expected_minor=expected_minor, actual_minor=actual_minor,
            discrepancy_minor=disc, is_matched=is_matched,
        )

    # 2. Match settlements to bank statement entries by UTR.
    settlements = Settlement.objects.filter(
        merchant=merchant,
        period_end__gte=period_start, period_start__lte=period_end,
    )
    stmts_by_utr = {s.utr: s for s in
                    BankStatement.objects.filter(merchant=merchant).exclude(utr="").filter(
                        statement_date__gte=period_start, statement_date__lte=period_end)}
    for s in settlements:
        if not s.utr:
            continue
        bs = stmts_by_utr.get(s.utr)
        actual = bs.amount_minor if bs else 0
        is_matched = bool(bs) and actual == s.net_amount_minor
        ReconciliationMatch.objects.create(
            run=run, match_type=ReconciliationMatch.MatchType.SETTLEMENT_BANK,
            settlement=s, bank_statement=bs,
            expected_minor=s.net_amount_minor, actual_minor=actual,
            discrepancy_minor=actual - s.net_amount_minor, is_matched=is_matched,
        )

    run.total_expected = total_expected
    run.total_matched = total_matched
    run.total_unmatched = total_expected - total_matched
    run.discrepancies_minor = discrepancies
    run.status = ReconciliationRun.Status.COMPLETED
    run.finished_at = timezone.now()
    run.summary = {
        "expected_count": total_expected,
        "matched_count": total_matched,
        "unmatched_count": total_expected - total_matched,
        "discrepancies_minor": discrepancies,
    }
    run.save()
    return run
