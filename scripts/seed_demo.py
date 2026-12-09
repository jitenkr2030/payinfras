"""
Seed script for PayInfras demo data.

Run with:
    python manage.py shell -c "exec(open('scripts/seed_demo.py').read())"

or as a management command in the future. Creates:
- a Platform Super Admin
- a Demo organization + Merchant Owner + Finance Manager + Developer
- a Merchant with three connected providers (Razorpay, Cashfree, PhonePe)
- a routing rule (UPI → Razorpay, fallback Cashfree)
- a merchant API key (returned once at the end)
- ~250 historical PaymentIntents distributed over the last 30 days
  with ~92% success rate per provider
- billing plan + invoice
"""
from __future__ import annotations

import random
import uuid
from datetime import timedelta
from django.utils import timezone

from apps.identity.models import User, UserRole
from apps.organizations.models import Organization, OrganizationMember
from apps.merchants.models import Merchant
from apps.providers.models import Provider, ProviderAccount, ProviderCredential, ProviderApiStatus
from apps.providers.services import connect_provider_account, test_provider_account
from apps.routing.models import RoutingRule
from apps.payment_intents.models import PaymentIntent
from apps.transactions.models import Transaction, TransactionEvent
from apps.billing.models import Plan, MerchantSubscription, Invoice
from apps.developer_portal.models import ApiKey
from apps.integrations.models import WebhookEndpoint
from apps.payment_methods.models import PaymentMethod
from shared.encryption import encrypt_field

random.seed(42)


def _user(email, full_name, is_admin=False):
    user, created = User.objects.get_or_create(
        email=email,
        defaults={"username": email, "full_name": full_name, "is_platform_admin": is_admin},
    )
    if created:
        user.set_password("payinfras-demo-1234")
        user.save()
    return user


def seed():
    print("Seeding PayInfras demo data ...")
    admin = _user("platform@payinfras.com", "Platform Super Admin", is_admin=True)
    owner = _user("owner@demostore.in", "Demo Store Owner")
    finance = _user("finance@demostore.in", "Demo Finance Manager")
    developer = _user("dev@demostore.in", "Demo Developer")

    org, _ = Organization.objects.get_or_create(
        name="Keesh Demo Commerce Pvt Ltd",
        defaults={
            "legal_name": "Keesh Demo Commerce Private Limited",
            "website": "https://keesh.io",
            "country": "IN",
            "primary_currency": "INR",
            "tax_id": "GSTIN29ABCDE1234F1Z5",
            "verification_status": Organization.VerificationStatus.VERIFIED,
            "created_by": owner,
        },
    )
    OrganizationMember.objects.update_or_create(organization=org, user=owner, defaults={"role": UserRole.MERCHANT_OWNER})
    OrganizationMember.objects.update_or_create(organization=org, user=finance, defaults={"role": UserRole.FINANCE_MANAGER})
    OrganizationMember.objects.update_or_create(organization=org, user=developer, defaults={"role": UserRole.DEVELOPER})

    merchant, _ = Merchant.objects.get_or_create(
        merchant_code="PIKEESH01",
        defaults={
            "organization": org,
            "name": "Keesh Demo Store",
            "display_name": "Keesh.io",
            "default_currency": "INR",
            "country": "IN",
            "website": "https://keesh.io",
            "support_email": "support@keesh.io",
            "verification_status": Merchant.VerificationStatus.ACTIVE,
            "billing_plan": "growth",
        },
    )

    # ---- Providers ------------------------------------------------------
    providers = [
        Provider.objects.update_or_create(
            code="razorpay",
            defaults={
                "display_name": "Razorpay",
                "countries": "IN",
                "supported_payment_methods": ["upi", "card", "netbanking", "wallet", "emi"],
                "capabilities": ["payments.create", "payments.fetch_status", "payments.confirm",
                                  "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
                                  "settlements.fetch", "subscriptions.create"],
                "unsupported": ["payouts.create", "payouts.fetch_status"],
                "documentation_url": "https://razorpay.com/docs/",
                "is_active": True,
            },
        )[0],
        Provider.objects.update_or_create(
            code="cashfree",
            defaults={
                "display_name": "Cashfree",
                "countries": "IN",
                "supported_payment_methods": ["upi", "card", "netbanking", "wallet"],
                "capabilities": ["payments.create", "payments.fetch_status", "payments.confirm",
                                  "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
                                  "settlements.fetch", "payouts.create", "payouts.fetch_status",
                                  "subscriptions.create"],
                "unsupported": [],
                "documentation_url": "https://docs.cashfree.com/",
                "is_active": True,
            },
        )[0],
        Provider.objects.update_or_create(
            code="phonepe",
            defaults={
                "display_name": "PhonePe PG",
                "countries": "IN",
                "supported_payment_methods": ["upi", "card", "netbanking"],
                "capabilities": ["payments.create", "payments.fetch_status", "payments.confirm",
                                  "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
                                  "settlements.fetch", "payouts.create", "payouts.fetch_status"],
                "unsupported": ["subscriptions.create"],
                "documentation_url": "https://developer.phonepe.com/",
                "is_active": True,
            },
        )[0],
        Provider.objects.update_or_create(
            code="payu",
            defaults={
                "display_name": "PayU",
                "countries": "IN",
                "supported_payment_methods": ["upi", "card", "netbanking", "emi"],
                "capabilities": ["payments.create", "payments.fetch_status", "payments.confirm",
                                  "refunds.initiate", "refunds.fetch_status", "webhooks.verify",
                                  "payouts.create", "payouts.fetch_status"],
                "unsupported": ["settlements.fetch"],
                "documentation_url": "https://onboarding.payu.in/",
                "is_active": True,
            },
        )[0],
    ]

    # Connect three provider accounts to the merchant.
    for prov in providers[:3]:
        result = connect_provider_account(
            merchant, prov.code, environment="sandbox",
            label="Primary", credentials={},
            merchant_reference=f"{prov.code.upper()}-ACCT-001",
        )
        if result.ok and result.provider_account:
            test_provider_account(result.provider_account)
            ProviderApiStatus.objects.update_or_create(
                provider=prov, environment="sandbox",
                defaults={"available": True, "success_rate_1h": random.uniform(0.85, 0.98)},
            )

    provider_accounts = list(ProviderAccount.objects.filter(merchant=merchant))
    razorpay_acct = next((a for a in provider_accounts if a.provider.code == "razorpay"), None)
    cashfree_acct = next((a for a in provider_accounts if a.provider.code == "cashfree"), None)

    # ---- Routing rules --------------------------------------------------
    RoutingRule.objects.update_or_create(
        merchant=merchant, name="UPI preferred → Razorpay",
        defaults={
            "type": RoutingRule.Type.PAYMENT_METHOD,
            "priority": 10,
            "payment_method": "upi",
            "preferred_provider_accounts": ([str(razorpay_acct.id), str(cashfree_acct.id)] if razorpay_acct and cashfree_acct else []),
            "is_active": True,
        },
    )
    RoutingRule.objects.update_or_create(
        merchant=merchant, name="Default fallback",
        defaults={
            "type": RoutingRule.Type.DEFAULT,
            "priority": 999,
            "preferred_provider_accounts": [str(a.id) for a in provider_accounts],
            "is_active": True,
        },
    )

    # ---- Payment methods ----------------------------------------------
    for code, name in PaymentMethod.Kind.choices:
        PaymentMethod.objects.update_or_create(
            code=code, defaults={"display_name": name, "is_active": True, "countries": "IN"}
        )

    # ---- Webhook endpoint ----------------------------------------------
    WebhookEndpoint.objects.update_or_create(
        merchant=merchant, url="https://keesh.io/webhooks/payinfras",
        defaults={"description": "Default merchant webhook", "is_active": True,
                  "api_version": "v1", "events": []},
    )

    # ---- Billing plan + subscription + invoice -------------------------
    growth_plan, _ = Plan.objects.update_or_create(
        code="growth", defaults={"name": "Growth", "price_minor": 299900,
                                  "currency": "INR", "api_calls_per_month": 250_000,
                                  "description": "For growing e-commerce", "is_active": True},
    )
    Plan.objects.update_or_create(code="free", defaults={"name": "Free", "price_minor": 0,
                                  "api_calls_per_month": 1000, "description": "For developers",
                                  "is_active": True})
    Plan.objects.update_or_create(code="starter", defaults={"name": "Starter", "price_minor": 99900,
                                  "api_calls_per_month": 50_000, "description": "For small businesses",
                                  "is_active": True})
    Plan.objects.update_or_create(code="business", defaults={"name": "Business", "price_minor": 999900,
                                  "api_calls_per_month": 1_000_000, "description": "For established businesses",
                                  "is_active": True})
    Plan.objects.update_or_create(code="enterprise", defaults={"name": "Enterprise", "price_minor": 0,
                                  "api_calls_per_month": 0, "description": "Custom pricing for large companies",
                                  "is_active": True})
    MerchantSubscription.objects.update_or_create(
        merchant=merchant, defaults={"plan": growth_plan, "status": MerchantSubscription.Status.ACTIVE,
                                      "renews_at": timezone.now() + timedelta(days=30)},
    )
    Invoice.objects.update_or_create(
        merchant=merchant, number="INV-2026-0001",
        defaults={"amount_minor": 299900, "currency": "INR",
                  "status": Invoice.Status.PAID, "paid_at": timezone.now(),
                  "period_start": (timezone.now() - timedelta(days=30)).date(),
                  "period_end": timezone.now().date(),
                  "usage_api_calls": 42150, "usage_amount_minor": 299900},
    )

    # ---- API key --------------------------------------------------------
    raw_key = ApiKey.generate(scope="live")
    api_key, _ = ApiKey.objects.update_or_create(
        merchant=merchant, name="Demo merchant server key",
        defaults={"key": raw_key, "key_hash": ApiKey.hash(raw_key), "scope": "live",
                  "permissions": ["payments.create", "payments.read", "transactions.read",
                                   "refunds.read", "payouts.read", "analytics.read",
                                   "settlements.read", "routing.read"],
                  "is_active": True, "rate_limit_per_min": 600},
    )

    # ---- Historical payment intents -----------------------------------
    if PaymentIntent.objects.filter(merchant=merchant).count() < 100:
        print("Generating ~250 historical payment intents over last 30 days ...")
        for i in range(250):
            days_ago = random.randint(0, 29)
            ts = timezone.now() - timedelta(days=days_ago, hours=random.randint(0, 23),
                                             minutes=random.randint(0, 59))
            method = random.choice(["upi", "upi", "upi", "card", "netbanking", "wallet"])
            amount = random.choice([49900, 99900, 149900, 19900, 249900, 49900, 79900])
            ref = f"ORDER-{10000 + i}"
            idem = f"order-{10000 + i}"

            intent = PaymentIntent.objects.create(
                merchant=merchant, reference=ref, amount_minor=amount, currency="INR",
                status=PaymentIntent.Status.CREATED, idempotency_key=idem,
                payment_method=method, return_url="https://keesh.io/payment-result",
                created_at=ts, updated_at=ts + timedelta(minutes=1),
            )
            # Pick a provider account that supports the chosen method.
            candidate_accounts = [a for a in provider_accounts
                                  if method in (a.provider.supported_payment_methods or [])]
            if not candidate_accounts:
                candidate_accounts = provider_accounts
            acct = random.choice(candidate_accounts)
            # Simulate ~92% success per provider.
            ok = random.random() < 0.92
            tx_status = Transaction.Status.SUCCEEDED if ok else Transaction.Status.FAILED
            tx = Transaction.objects.create(
                intent=intent, provider_account=acct,
                provider_payment_id=f"sim_{i:05d}_{acct.provider.code}",
                amount_minor=amount, currency="INR", payment_method=method,
                status=tx_status,
                auth_url="https://example.com/checkout",
                fees_minor=int(amount * 0.02), tax_minor=int(amount * 0.0036),
                created_at=ts, updated_at=ts + timedelta(minutes=1),
            )
            intent.selected_provider_account = acct
            intent.status = (PaymentIntent.Status.SUCCEEDED if ok else PaymentIntent.Status.FAILED)
            intent.attempts = 1
            intent.save()
            TransactionEvent.objects.create(intent=intent, transaction=tx,
                                             type=TransactionEvent.Type.SUCCEEDED if ok else TransactionEvent.Type.FAILED,
                                             message="Simulated historical transaction",
                                             created_at=ts + timedelta(minutes=1))
    print("Seed complete.")
    print("==========================================================")
    print("Login (Merchant Owner):    owner@demostore.in  /  payinfras-demo-1234")
    print("Login (Finance Manager):    finance@demostore.in  /  payinfras-demo-1234")
    print("Login (Developer):          dev@demostore.in  /  payinfras-demo-1234")
    print("Login (Platform Admin):     platform@payinfras.com  /  payinfras-demo-1234")
    print(f"Merchant ID:               {merchant.id}")
    print(f"Merchant code:             {merchant.merchant_code}")
    print(f"Live API key (returned once): {raw_key}")
    print("==========================================================")


if __name__ == "__main__":
    seed()
else:
    # Allow `python manage.py shell -c "exec(open('scripts/seed_demo.py').read())"`
    seed()
