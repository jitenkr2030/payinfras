"""Integration URL routes."""
from django.urls import path

from .views import (ProviderApiVersionListCreateView, WebhookEndpointDetailView,
                    WebhookEndpointListCreateView)

urlpatterns = [
    path("endpoints/", WebhookEndpointListCreateView.as_view(), name="endpoints"),
    path("endpoints/<uuid:id>/", WebhookEndpointDetailView.as_view(), name="endpoint-detail"),
    path("versions/", ProviderApiVersionListCreateView.as_view(), name="versions"),
]
