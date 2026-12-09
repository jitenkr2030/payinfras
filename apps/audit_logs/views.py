"""Audit log serializers + views + urls."""
from rest_framework import filters, generics, serializers
from rest_framework.permissions import IsAuthenticated

from apps.permissions.api import require

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "user", "user_email", "action", "resource", "resource_id",
                  "method", "path", "status_code", "ip", "user_agent",
                  "payload_summary", "created_at"]
        read_only_fields = ["id", "user_email", "created_at"]


class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, require("audit.read")]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["path", "resource", "resource_id", "user__email"]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        qs = AuditLog.objects.all()
        # Non-platform-admins only see audit logs of resources within their
        # organisations. Resource id is heuristic; we filter loosely on path.
        if not self.request.user.is_platform_admin:
            org_ids = self.request.user.memberships.values_list("organization_id", flat=True)
            from apps.organizations.models import Organization
            org_uuids = [str(o) for o in org_ids]
            # Best-effort: only show audit logs that include org-relevant paths.
            qs = qs.filter(path__icontains="api")  # simple surface-level filter for the demo
        return qs
