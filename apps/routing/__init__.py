"""
Routing app — Product 3: PayInfras Route.

Implements:
- routing_rules (§7) — merchant's routing policy configuration;
- routing_decisions (§7) — why a provider was selected;
- the routing engine — rule-based, payment-method-based, amount-based,
  availability / success-rate / cost-aware, with automatic failover where
  safe, manual override, and routing performance reports (§3 Routing
  Engine, §10 lifecycle "Check routing policy → Select eligible provider").

The merchant controls the policy; PayInfras evaluates it deterministically
and records the decision so that every payment choice is auditable.
"""
default_app_config = "apps.routing.apps.RoutingConfig"
