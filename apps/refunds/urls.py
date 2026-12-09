"""Refund URL routes."""
from django.urls import path

from .views import RefundDetailView, RefundListCreateView, RefundSyncView

urlpatterns = [
    path("", RefundListCreateView.as_view(), name="list-create"),
    path("<uuid:id>/", RefundDetailView.as_view(), name="detail"),
    path("<uuid:id>/sync/", RefundSyncView.as_view(), name="sync"),
]
