"""Subscription URL routes."""
from django.urls import path

from .views import SubscriptionDetailView, SubscriptionListView

urlpatterns = [
    path("", SubscriptionListView.as_view(), name="list"),
    path("<uuid:id>/", SubscriptionDetailView.as_view(), name="detail"),
]
