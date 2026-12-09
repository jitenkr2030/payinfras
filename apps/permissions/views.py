"""Read-only views exposing the role/permission catalog for the UI."""
from __future__ import annotations

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.models import UserRole
from apps.permissions.services import PERMISSIONS, ROLE_PERMISSIONS


class PermissionCatalogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "permissions": sorted(PERMISSIONS),
            "roles": [
                {
                    "role": role,
                    "label": UserRole(role).label,
                    "permissions": sorted(ROLE_PERMISSIONS.get(role, set())),
                }
                for role, _ in UserRole.choices
            ],
        })
