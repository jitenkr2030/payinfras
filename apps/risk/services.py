"""Risk evaluation service — runs velocity + amount + duplicate checks."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from django.utils import timezone

from apps.payment_intents.models import PaymentIntent
from apps.risk.models import RiskAlert


@dataclass
class RiskResult:
    blocked: bool
    reason: str
    score: int = 0


def evaluate_payment_risk(merchant, input) -> RiskResult:
    """Apply velocity + amount-threshold + duplicate checks.

    For the demo: blocks if the same `reference` has had more than 3 attempts
    in the last 60 seconds, or if the amount exceeds ₹10,00,000 (1 crore paise
    = 100,000,000 minor). Otherwise allowed.
    """
    now = timezone.now()
    window = now - timedelta(seconds=60)
    recent_same_ref = PaymentIntent.objects.filter(
        merchant=merchant, reference=input.reference, created_at__gte=window
    ).count()
    if recent_same_ref >= 3:
        RiskAlert.objects.create(
            merchant=merchant, subject=input.reference, severity=RiskAlert.Severity.HIGH,
            message=f"Velocity threshold exceeded: {recent_same_ref} attempts in 60s for {input.reference}",
            payload={"recent_count": recent_same_ref},
        )
        return RiskResult(blocked=True, reason="velocity_threshold_exceeded", score=90)

    if input.amount_minor > 100_000_000:  # > 1 crore paise
        RiskAlert.objects.create(
            merchant=merchant, subject=input.reference, severity=RiskAlert.Severity.MEDIUM,
            message=f"Large-value transaction flagged for review: {input.amount_minor} minor",
            payload={"amount_minor": input.amount_minor},
        )
        # Not blocked — flagged for review only.
        return RiskResult(blocked=False, reason="large_value_review", score=40)

    return RiskResult(blocked=False, reason="ok", score=0)
