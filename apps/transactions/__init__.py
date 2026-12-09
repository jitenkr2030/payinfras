"""
Transactions app.

A `Transaction` records an actual provider-side attempt against a payment
intent — one intent may have multiple transactions (retries / failovers).
`TransactionEvent` is the immutable append-only lifecycle log (§10 safeguards:
"Financial event history must be immutable").
"""
default_app_config = "apps.transactions.apps.TransactionsConfig"
