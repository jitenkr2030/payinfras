# PayInfras — Independent Payment Infrastructure Platform

> **One integration. Multiple payment providers. Complete payment control.**

PayInfras sits above multiple payment providers and banks. Businesses connect
their own authorised payment provider accounts; PayInfras routes, reconciles,
and reports across all of them through one unified API.

This is a reference Django implementation of the PayInfras business & product
blueprint: a modular monolith with clean boundaries so that high-volume
components can later be extracted into independent services. The central
payment engine never references provider-specific code — every provider is
reached through an explicit `ProviderAdapter` interface, and unsupported
operations are surfaced explicitly rather than faked.

---

## Stack

| Layer        | Technology                           |
|--------------|--------------------------------------|
| Backend      | Django 5.0 + Django REST framework   |
| Frontend     | Next.js + TypeScript (planned)        |
| Database     | PostgreSQL (SQLite for the demo)     |
| Cache        | Redis                                |
| Task queue   | Celery                               |
| Analytics    | ClickHouse (planned)                 |
| API docs     | OpenAPI                              |
| Infrastructure | Docker + Linux                    |

The demo runs on SQLite + an in-process Celery task executor, so it boots
with no external services. To switch to Postgres + Redis + a real broker,
edit `.env` (or use `docker-compose up`).

---

## Project structure

```
payinfras/
├── config/                # Django project (settings, urls, celery, asgi/wsgi)
│   └── settings/{base,local,production}.py
├── apps/                  # Domain applications (one app per bounded context)
│   ├── identity/          # users, JWT + API key auth, RBAC
│   ├── organizations/     # organizations + members
│   ├── merchants/         # merchant profiles
│   ├── teams/             # sub-teams within an organization
│   ├── permissions/       # role-to-permission matrix
│   ├── providers/         # provider catalog + adapter interface + adapters
│   ├── integrations/      # webhook endpoint registration, API versions
│   ├── payment_methods/   # UPI / Card / Net Banking / Wallet / EMI catalog
│   ├── payment_intents/   # the central payment engine
│   ├── transactions/      # provider transactions + immutable lifecycle events
│   ├── routing/           # routing engine + rules + decisions
│   ├── refunds/           # full + partial refund tracking
│   ├── payouts/           # payout initiation
│   ├── settlements/       # expected + actual settlement tracking
│   ├── reconciliation/    # transaction ↔ settlement ↔ bank matching
│   ├── subscriptions/     # recurring payment orchestration
│   ├── webhooks/          # outbound (signed) + inbound (verified) webhooks
│   ├── risk/              # velocity, suspicious pattern, alert rules
│   ├── analytics/         # dashboard tiles + provider performance + timeseries
│   ├── notifications/     # transactional notifications (email/SMS/in-app)
│   ├── developer_portal/  # API keys + idempotency keys
│   ├── billing/           # SaaS plans, subscriptions, invoices
│   ├── audit_logs/        # immutable activity log + middleware
│   └── platform_admin/    # Platform Super Admin controls
├── shared/                # cross-cutting utilities
│   ├── encryption/         # field-level encryption (Fernet, optional fallback)
│   ├── idempotency/        # idempotency store
│   ├── events/             # in-process event bus
│   ├── money/              # minor-units money helpers (never float)
│   └── exceptions/         # domain exceptions + DRF exception handler
├── scripts/seed_demo.py   # demo data: org, merchant, providers, 250 intents
├── docker/                # Docker assets (reserved)
├── requirements/          # base.txt + dev.txt
├── templates/dashboard/   # bundled merchant dashboard (single-page HTML)
└── manage.py
```

---

## Architecture: the provider interface

The blueprint's central principle (§6): **never allow Razorpay-specific
logic to enter the central transaction engine**. PayInfras enforces this
with an abstract `ProviderAdapter` that every provider implements.

```
        Payment Engine (apps/payment_intents)
                       │
              Provider Interface (apps/providers/adapter.py)
                       │
        ┌──────────────┼──────────────┬──────────────┐
        │              │              │              │
   Razorpay        Cashfree         PayU         PhonePe PG
```

Each adapter declares its `capabilities` set; calling an unsupported
operation raises `UnsupportedOperation` instead of silently faking the call.
This is why `PayU` (which gets settlements via reports, not API) does not
declare `settlements.fetch`, and why `Razorpay` (which doesn't expose payouts
under the same key path) does not declare `payouts.create`.

---

## Quick start (local, no Docker)

```bash
# 1. Install dependencies
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # pulls in requirements/dev.txt + requirements/base.txt

# 2. Configure environment
cp .env.example .env

# 3. Apply migrations
python manage.py migrate

# 4. Seed demo data (creates demo org, merchant, providers, 250 historical intents)
python manage.py shell -c 'exec(open("scripts/seed_demo.py").read())'

# 5. Run the server
python manage.py runserver
```

Open:
- **Merchant dashboard** → http://127.0.0.1:8000/
- **API root** → http://127.0.0.1:8000/api/v1/
- **Admin** → http://127.0.0.1:8000/admin/
- **Health** → http://127.0.0.1:8000/health/

### Demo logins

All four demo accounts share the password `payinfras-demo-1234`:

| Email                     | Role                  |
|---------------------------|-----------------------|
| `owner@demostore.in`      | Merchant Owner        |
| `finance@demostore.in`    | Finance Manager       |
| `dev@demostore.in`        | Developer             |
| `platform@payinfras.com`  | Platform Super Admin  |

A live API key for the demo merchant is printed once at the end of the seed
script; use it as `Authorization: Bearer pi_live_…`.

---

## Quick start (Docker)

```bash
docker-compose up --build
```

This brings up Postgres, Redis, the Django API on `:8000`, and a Celery
worker. The API container migrates, seeds the demo, and starts the dev
server automatically.

---

## API surface (v1)

Base URL: `/api/v1/`

### Authentication
| Method | Endpoint                 | Purpose          |
|--------|--------------------------|------------------|
| POST   | `/auth/register/`        | Register a user  |
| POST   | `/auth/login/`           | Get JWT access + refresh |
| POST   | `/auth/refresh/`         | Refresh access   |
| GET    | `/auth/me/`              | Current user     |

### Merchants
| Method | Endpoint                  |
|--------|---------------------------|
| GET    | `/merchants/`              |
| POST   | `/merchants/`              |
| GET    | `/merchants/{id}/`         |
| PATCH  | `/merchants/{id}/`         |

### Providers (PayInfras Connect)
| Method | Endpoint                        |
|--------|---------------------------------|
| GET    | `/providers/catalog/`           |
| POST   | `/providers/connect/`           |
| GET    | `/providers/`                   |
| GET    | `/providers/{id}/`              |
| PATCH  | `/providers/{id}/`              |
| DELETE | `/providers/{id}/`              |
| POST   | `/providers/{id}/test/`         |

### Payment intents (central engine)
| Method | Endpoint                            | Notes                            |
|--------|-------------------------------------|----------------------------------|
| POST   | `/payment-intents/`                 | Requires `Idempotency-Key` header |
| GET    | `/payment-intents/{id}/`            |                                  |
| POST   | `/payment-intents/{id}/confirm/`     |                                  |

### Transactions, refunds, payouts, settlements, reconciliation, routing
| Method | Endpoint                          |
|--------|-----------------------------------|
| GET    | `/transactions/`                  |
| GET    | `/transactions/{id}/`             |
| POST   | `/refunds/`                        |
| GET    | `/refunds/{id}/`                   |
| POST   | `/refunds/{id}/sync/`              |
| POST   | `/payouts/`                        |
| GET    | `/payouts/{id}/`                   |
| GET    | `/settlements/`                   |
| GET    | `/settlements/expected/`          |
| POST   | `/settlements/import/`            |
| POST   | `/reconciliation/run/`            |
| GET    | `/reconciliation/runs/`           |
| GET    | `/reconciliation/runs/{id}/unmatched/` |
| GET    | `/reconciliation/runs/{id}/export/`     |
| GET    | `/routing/rules/`                 |
| POST   | `/routing/rules/`                 |
| PATCH  | `/routing/rules/{id}/`            |
| POST   | `/routing/simulate/`              |
| GET    | `/routing/decisions/`             |
| GET    | `/routing/performance/`           |

### Analytics, developer portal, billing, audit, platform admin
| Method | Endpoint                  |
|--------|---------------------------|
| GET    | `/analytics/overview/`    |
| GET    | `/analytics/providers/`   |
| GET    | `/analytics/timeseries/`  |
| GET    | `/developer/api-keys/`     |
| POST   | `/developer/api-keys/create/` |
| GET    | `/billing/plans/`         |
| GET    | `/billing/subscriptions/`  |
| GET    | `/billing/invoices/`      |
| GET    | `/audit/`                 |
| GET    | `/platform/overview/`     |
| GET    | `/platform/verification-queue/` |
| POST   | `/platform/merchants/{id}/verify/` |

### Inbound provider webhooks
Providers POST signed payloads to:
```
POST /webhooks/<provider_code>/<provider_account_id>/
```
Every payload is signature-verified using the adapter's `verify_webhook`
implementation; unsigned or wrongly-signed payloads are rejected with HTTP
400.

### Webhook events PayInfras emits (outbound)
`payment.created`, `payment.processing`, `payment.succeeded`,
`payment.failed`, `payment.requires_action`, `refund.created`,
`refund.processed`, `refund.failed`, `settlement.created`,
`settlement.processed`, `payout.created`, `payout.processed`,
`payout.failed`. Outbound payloads are HMAC-SHA256-signed and delivered with
exponential-backoff retries.

---

## Example: create a payment intent

```http
POST /api/v1/payment-intents/
Authorization: Bearer YOUR_API_KEY
Idempotency-Key: order-10001
Content-Type: application/json

{
  "merchant_id": "361e780b-2ade-4851-8b62-c82db70b7050",
  "amount": 149900,
  "currency": "INR",
  "reference": "ORDER-10001",
  "payment_method": "upi",
  "return_url": "https://example.com/payment-result"
}
```

The platform then:
1. Validates the merchant and request.
2. Checks the idempotency key.
3. Applies risk checks.
4. Evaluates the routing policy.
5. Selects an eligible provider account.
6. Dispatches to the provider through its adapter.
7. Returns a normalised payment response.
8. (Async) processes the provider's signed webhook and updates status.
9. Notifies the merchant's webhook endpoint.

---

## Security & compliance

This implementation follows the blueprint (§11) for security:

- **Authentication**: JWT (HS256) access + refresh tokens, plus merchant API
  keys (returned once at create time, stored as `pi_live_…` / `pi_test_…`).
- **API keys**: scoped to a merchant, carry a permission subset, rate-limited
  per minute, expiry-protected.
- **Encryption**: TLS in transit; provider credentials are encrypted at rest
  with Fernet (AES-128-CBC + HMAC-SHA256) when `cryptography` is installed,
  with an HMAC-based fallback so the demo runs without the dependency.
- **Webhooks**: signature verification on both inbound (provider) and
  outbound (merchant) sides.
- **Idempotency**: every payment, refund and payout request carries an
  idempotency key; reusing the same key with the same body returns the
  previous response.
- **Audit**: every authenticated API write is recorded immutably in
  `audit_logs`.
- **RBAC**: six roles (Platform Super Admin, Merchant Owner, Finance
  Manager, Developer, Operations Manager, Auditor / Read-only), with a
  role-to-permission matrix enforced in `apps/permissions`.

### Indian regulatory posture

PayInfras is positioned as a **technology layer**, not a regulated payment
aggregator. The platform does not receive or pool customer funds, does not
operate independent settlement accounts, and does not represent itself as
an authorised Payment Aggregator. Merchants connect their own authorised
provider accounts. Always obtain a legal review of the exact payment flow
before commercial launch. See §11 of the blueprint for the full rationale
and links to the RBI Payment Aggregator Master Direction and NPCI UPI FAQs.

### Card data handling

The platform does not store raw card numbers, CVVs or sensitive
authentication data. It uses provider-hosted checkout / tokenisation wherever
possible and assesses applicable PCI DSS obligations.

---

## Financial data rule

All monetary amounts are stored as **integer minor units** (paise for INR),
never floating point. `shared/money/` provides `to_minor_units`,
`to_major_units`, `format_money`, and currency-precision helpers used
consistently across the platform.

---

## Testing the demo end-to-end

```bash
# 1. Log in as the merchant owner
TOKEN=$(curl -sS -X POST http://127.0.0.1:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"owner@demostore.in","password":"payinfras-demo-1234"}' \
  | python -c "import json,sys; print(json.load(sys.stdin)['access'])")

# 2. Read the merchant dashboard tiles
curl -sS "http://127.0.0.1:8000/api/v1/analytics/overview/?days=30" \
  -H "Authorization: Bearer $TOKEN"

# 3. Create a payment intent (idempotent)
curl -sS -X POST http://127.0.0.1:8000/api/v1/payment-intents/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: order-test-1" \
  -d '{"merchant_id":"361e780b-2ade-4851-8b62-c82db70b7050",
       "amount":149900,"currency":"INR","reference":"ORDER-TEST-1","payment_method":"upi"}'

# 4. Simulate routing
curl -sS -X POST http://127.0.0.1:8000/api/v1/routing/simulate/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"merchant_id":"361e780b-2ade-4851-8b62-c82db70b7050",
       "amount_minor":149900,"payment_method":"upi"}'

# 5. Run reconciliation
curl -sS -X POST http://127.0.0.1:8000/api/v1/reconciliation/run/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"merchant_id":"361e780b-2ade-4851-8b62-c82db70b7050",
       "period_start":"2026-11-08","period_end":"2026-12-08"}'
```

---

## Roadmap (per blueprint)

- Next.js + TypeScript merchant dashboard (the bundled HTML is a stand-in)
- Developer portal with SDK downloads + interactive docs
- React Native mobile app for merchant owners and operations
- ClickHouse-backed analytics warehouse
- Real provider adapter integrations (each requires merchant-authorized
  credentials, provider approval and access to the relevant APIs)
- Webhook delivery retry worker (Celery beat)
- Multi-currency settlement reconciliation
- Subscription billing cycle execution

---

## Disclaimer

Provider integrations (Razorpay, Cashfree, PayU, PhonePe PG) are target
integrations, not confirmed partnerships. Every integration requires
merchant-authorized credentials, provider approval and access to the
relevant APIs. The bundled mock adapter (`apps/providers/adapters/mock.py`)
makes the platform fully bootable for development and demos without real
provider credentials.
