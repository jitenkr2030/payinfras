"""Billing URL routes."""
from django.urls import path

from .views import InvoiceListView, PlanListView, SubscriptionListView

urlpatterns = [
    path("plans/", PlanListView.as_view(), name="plans"),
    path("subscriptions/", SubscriptionListView.as_view(), name="subscriptions"),
    path("invoices/", InvoiceListView.as_view(), name="invoices"),
]
