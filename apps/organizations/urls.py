"""Organization URL routes."""
from django.urls import path

from .views import (MemberDetailView, MemberListView, OrganizationDetailView,
                    OrganizationListCreateView)

urlpatterns = [
    path("", OrganizationListCreateView.as_view(), name="list"),
    path("<uuid:id>/", OrganizationDetailView.as_view(), name="detail"),
    path("<uuid:org_id>/members/", MemberListView.as_view(), name="members"),
    path("<uuid:org_id>/members/<uuid:pk>/", MemberDetailView.as_view(), name="member-detail"),
]
