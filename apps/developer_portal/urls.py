"""Developer portal URL routes."""
from django.urls import path

from .views import (ApiKeyCreateView, ApiKeyDetailView, ApiKeyListView,
                    DeveloperOverviewView)

urlpatterns = [
    path("", DeveloperOverviewView.as_view(), name="overview"),
    path("api-keys/", ApiKeyListView.as_view(), name="keys-list"),
    path("api-keys/create/", ApiKeyCreateView.as_view(), name="keys-create"),
    path("api-keys/<uuid:id>/", ApiKeyDetailView.as_view(), name="key-detail"),
]
