"""Reconciliation URL routes."""
from django.urls import path

from .views import (ExportReportView, ReconciliationRunDetailView,
                    ReconciliationRunListView, RunReconView, UnmatchedReportView)

urlpatterns = [
    path("runs/", ReconciliationRunListView.as_view(), name="runs"),
    path("run/", RunReconView.as_view(), name="run"),
    path("runs/<uuid:id>/", ReconciliationRunDetailView.as_view(), name="run-detail"),
    path("runs/<uuid:id>/unmatched/", UnmatchedReportView.as_view(), name="unmatched"),
    path("runs/<uuid:id>/export/", ExportReportView.as_view(), name="export"),
]
