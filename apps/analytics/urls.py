"""Analytics URL routes."""
from django.urls import path

from .views import MerchantOverviewView, ProviderPerformanceView, TimeseriesView

urlpatterns = [
    path("overview/", MerchantOverviewView.as_view(), name="overview"),
    path("providers/", ProviderPerformanceView.as_view(), name="providers"),
    path("timeseries/", TimeseriesView.as_view(), name="timeseries"),
]
