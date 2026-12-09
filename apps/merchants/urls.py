"""Merchant URL routes."""
from django.urls import path

from .views import MerchantDetailView, MerchantListCreateView

urlpatterns = [
    path("", MerchantListCreateView.as_view(), name="list"),
    path("<uuid:id>/", MerchantDetailView.as_view(), name="detail"),
]
