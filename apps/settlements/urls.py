"""Settlement URL routes."""
from django.urls import path

from .views import (ExpectedSettlementView, ImportSettlementView,
                    SettlementDetailView, SettlementListView)

urlpatterns = [
    path("", SettlementListView.as_view(), name="list"),
    path("expected/", ExpectedSettlementView.as_view(), name="expected"),
    path("import/", ImportSettlementView.as_view(), name="import"),
    path("<uuid:id>/", SettlementDetailView.as_view(), name="detail"),
]
