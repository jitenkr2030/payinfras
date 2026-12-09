"""Payout URL routes."""
from django.urls import path

from .views import PayoutDetailView, PayoutListCreateView

urlpatterns = [
    path("", PayoutListCreateView.as_view(), name="list-create"),
    path("<uuid:id>/", PayoutDetailView.as_view(), name="detail"),
]
