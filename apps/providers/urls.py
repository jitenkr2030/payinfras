"""Provider URL routes."""
from django.urls import path

from .views import (ConnectProviderView, ProviderAccountDetailView,
                    ProviderAccountListView, ProviderCatalogView,
                    TestProviderAccountView)

urlpatterns = [
    path("catalog/", ProviderCatalogView.as_view(), name="catalog"),
    path("connect/", ConnectProviderView.as_view(), name="connect"),
    path("", ProviderAccountListView.as_view(), name="list"),
    path("<uuid:id>/", ProviderAccountDetailView.as_view(), name="detail"),
    path("<uuid:id>/test/", TestProviderAccountView.as_view(), name="test"),
]
