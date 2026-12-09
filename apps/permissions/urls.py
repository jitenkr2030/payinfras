"""Permission catalog URL routes."""
from django.urls import path

from .views import PermissionCatalogView

urlpatterns = [
    path("catalog/", PermissionCatalogView.as_view(), name="catalog"),
]
