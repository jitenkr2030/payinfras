"""Webhook delivery URL routes."""
from django.urls import path

from .views import WebhookDeliveryDetailView, WebhookDeliveryListView

urlpatterns = [
    path("deliveries/", WebhookDeliveryListView.as_view(), name="deliveries"),
    path("deliveries/<uuid:id>/", WebhookDeliveryDetailView.as_view(), name="delivery-detail"),
]
