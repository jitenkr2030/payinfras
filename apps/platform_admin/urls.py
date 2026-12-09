"""Platform admin URL routes."""
from django.urls import path

from .views import (PlatformOverviewView, PlatformSettingsView,
                    VerificationQueueView, VerifyMerchantView)

urlpatterns = [
    path("overview/", PlatformOverviewView.as_view(), name="overview"),
    path("verification-queue/", VerificationQueueView.as_view(), name="verification-queue"),
    path("merchants/<uuid:id>/verify/", VerifyMerchantView.as_view(), name="verify-merchant"),
    path("settings/", PlatformSettingsView.as_view(), name="settings"),
]
