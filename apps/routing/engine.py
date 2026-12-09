"""
The routing engine.

Responsible for selecting an eligible provider account for a payment intent.
The selection algorithm follows the blueprint (§3 Routing Engine, §10
lifecycle) and is auditable — every decision is recorded as a
`RoutingDecision` so the merchant can later review "why was provider B
selected for order #10001".

Inputs:
- `intent`        — the PaymentIntent being routed.
- connected provider accounts for the merchant, with their adapter
  capabilities and current availability state.

Algorithm:
1. Candidate pool = active, connected provider accounts of the merchant,
   filtered by adapter capability (`payments.create`) and by supported
   payment method.
2. Apply routing rules in priority order:
     a. payment_method match → prefer the rule's preferred list;
     b. amount_range match;
     c. fallback rule (used when higher-priority selections are unavailable);
     d. default rule.
3. Within a rule's preferred list, skip any candidate marked unavailable or
   below an explicit success-rate threshold; pick the first eligible.
4. If no rule yields a candidate, fall back to the highest-ranked candidate
   in the pool that supports the requested payment method.
5. Record a RoutingDecision.

Routing is a pure function of state and never makes network calls to
providers — only `create_payment` on the adapter does.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from django.utils import timezone

from apps.payment_intents.models import PaymentIntent
from apps.providers.models import ProviderAccount, ProviderApiStatus
from apps.providers.registry import get_adapter_class
from apps.routing.models import RoutingDecision, RoutingRule, RoutingPerformance


@dataclass
class RoutingOutcome:
    provider_account: Optional[ProviderAccount]
    reason: str
    candidates_evaluated: list[dict] = field(default_factory=list)
    rule_id: Optional[str] = None


def _candidate_pool(merchant, payment_method: str) -> list[ProviderAccount]:
    qs = ProviderAccount.objects.filter(
        merchant=merchant,
        status=ProviderAccount.Status.CONNECTED,
        provider__is_active=True,
    ).select_related("provider").prefetch_related("credentials").order_by("priority")
    pool = []
    for acct in qs:
        cls = get_adapter_class(acct.provider.code)
        if "payments.create" not in cls.capabilities:
            continue
        if payment_method and payment_method not in cls.supported_payment_methods:
            continue
        pool.append(acct)
    return pool


def _is_available(provider_account: ProviderAccount) -> bool:
    """Use the latest ProviderApiStatus to short-circuit known-down providers."""
    status = ProviderApiStatus.objects.filter(
        provider=provider_account.provider, environment=provider_account.environment
    ).first()
    if status is None:
        return True
    return status.available


def _success_rate(provider_account) -> float:
    rp = RoutingPerformance.objects.filter(provider_account=provider_account).first()
    return rp.success_rate_30d if rp else 1.0


def _matches_rule(rule: RoutingRule, intent: PaymentIntent) -> bool:
    if not rule.is_active:
        return False
    if rule.payment_method and rule.payment_method != intent.payment_method:
        return False
    if rule.amount_min_minor is not None and intent.amount_minor < rule.amount_min_minor:
        return False
    if rule.amount_max_minor is not None and intent.amount_minor > rule.amount_max_minor:
        return False
    if rule.currency and rule.currency != intent.currency:
        return False
    return True


def route(intent: PaymentIntent) -> RoutingOutcome:
    """Select an eligible provider account for `intent`."""

    candidates = _candidate_pool(intent.merchant, intent.payment_method)
    evaluated = [
        {
            "provider_account_id": str(a.id),
            "provider_code": a.provider.code,
            "available": _is_available(a),
            "success_rate_30d": _success_rate(a),
        }
        for a in candidates
    ]

    rules = RoutingRule.objects.filter(merchant=intent.merchant, is_active=True).order_by("priority", "created_at")

    for rule in rules:
        if not _matches_rule(rule, intent):
            continue
        preferred_ids = [str(x) for x in (rule.preferred_provider_accounts or [])]
        for pid in preferred_ids:
            acct = next((a for a in candidates if str(a.id) == pid), None)
            if acct is None:
                continue
            if not _is_available(acct):
                continue
            if _success_rate(acct) < 0.5:
                continue
            return RoutingOutcome(
                provider_account=acct,
                reason=f"Matched rule '{rule.name}' ({rule.type})",
                candidates_evaluated=evaluated,
                rule_id=str(rule.id),
            )

    # No rule produced a pick → fall back to the first eligible candidate that
    # supports the requested method (availability-aware).
    for acct in candidates:
        if _is_available(acct) and _success_rate(acct) >= 0.5:
            return RoutingOutcome(
                provider_account=acct,
                reason="Default fallback (no rule matched, first eligible)",
                candidates_evaluated=evaluated,
            )

    # Last resort: any candidate, even if below threshold.
    if candidates:
        acct = candidates[0]
        return RoutingOutcome(provider_account=acct, reason="Last-resort fallback",
                               candidates_evaluated=evaluated)

    return RoutingOutcome(provider_account=None, reason="No eligible provider",
                          candidates_evaluated=evaluated)


def record_decision(intent: PaymentIntent, outcome: RoutingOutcome) -> Optional[RoutingDecision]:
    if outcome.provider_account is None:
        return None
    rule = None
    if outcome.rule_id:
        rule = RoutingRule.objects.filter(id=outcome.rule_id).first()
    return RoutingDecision.objects.create(
        intent=intent,
        rule=rule,
        selected_provider_account=outcome.provider_account,
        reason=outcome.reason,
        candidate_count=len(outcome.candidates_evaluated),
        candidates_evaluated=outcome.candidates_evaluated,
    )
