"""Team URL routes."""
from django.urls import path

from .views import TeamDetailView, TeamListCreateView

urlpatterns = [
    path("", TeamListCreateView.as_view(), name="list"),
    path("<uuid:id>/", TeamDetailView.as_view(), name="detail"),
]
