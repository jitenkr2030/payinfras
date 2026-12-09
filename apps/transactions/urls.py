"""Transaction URL routes."""
from django.urls import path

from .views import TransactionDetailView, TransactionListView

urlpatterns = [
    path("", TransactionListView.as_view(), name="list"),
    path("<uuid:id>/", TransactionDetailView.as_view(), name="detail"),
]
