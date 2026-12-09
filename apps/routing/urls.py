"""Routing URL routes (§8 Routing APIs)."""
from django.urls import path

from .views import (RoutingDecisionListView, RoutingPerformanceListView,
                    RoutingRuleDetailView, RoutingRuleListCreateView,
                    RoutingSimulateView)

urlpatterns = [
    path("rules/", RoutingRuleListCreateView.as_view(), name="rules"),
    path("rules/<uuid:id>/", RoutingRuleDetailView.as_view(), name="rule-detail"),
    path("simulate/", RoutingSimulateView.as_view(), name="simulate"),
    path("decisions/", RoutingDecisionListView.as_view(), name="decisions"),
    path("performance/", RoutingPerformanceListView.as_view(), name="performance"),
]
