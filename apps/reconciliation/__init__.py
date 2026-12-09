"""
Reconciliation app — Product 4: PayInfras Recon.

Matches provider settlement batches against PayInfras transaction records
and bank statement entries to detect settlement discrepancies, refund
reconciliation, fee and GST reconciliation. Outputs unmatched transaction
reports and Excel/CSV exports. Also useful for finance teams that don't use
the full payment orchestration platform.
"""
default_app_config = "apps.reconciliation.apps.ReconciliationConfig"
