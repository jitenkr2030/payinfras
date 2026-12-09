"""Payment-method URL routes."""
from django.urls import path

from .views import PaymentMethodListView, SupportedMatrixView

urlpatterns = [
    path("", PaymentMethodListView.as_view(), name="list"),
    path("matrix/", SupportedMatrixView.as_view(), name="matrix"),
]
