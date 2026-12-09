"""Risk URL routes."""
from django.urls import path

from .views import RiskAlertListView, RiskRuleListView

urlpatterns = [
    path("rules/", RiskRuleListView.as_view(), name="rules"),
    path("alerts/", RiskAlertListView.as_view(), name="alerts"),
]
