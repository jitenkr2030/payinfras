"""Payment intent URL routes (§8 Merchant APIs)."""
from django.urls import path

from .views import ConfirmIntentView, PaymentIntentDetailView, PaymentIntentListCreateView

urlpatterns = [
    path("", PaymentIntentListCreateView.as_view(), name="list-create"),
    path("<uuid:id>/", PaymentIntentDetailView.as_view(), name="detail"),
    path("<uuid:id>/confirm/", ConfirmIntentView.as_view(), name="confirm"),
]
