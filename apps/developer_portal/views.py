"""Developer portal serializers + views + urls (§8 — implicit)."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require
from apps.permissions.services import PERMISSIONS

from .models import ApiKey, IdempotencyKey


class ApiKeySerializer(serializers.ModelSerializer):
    key = serializers.CharField(read_only=True)
    permissions = serializers.JSONField(required=False)
    merchant_name = serializers.CharField(source="merchant.name", read_only=True)

    class Meta:
        model = ApiKey
        fields = ["id", "merchant", "merchant_name", "name", "key", "scope",
                  "permissions", "is_active", "expires_at", "last_used_at",
                  "request_count", "rate_limit_per_min", "created_at"]
        read_only_fields = ["id", "key", "last_used_at", "request_count",
                            "created_at", "merchant_name"]


class CreateApiKeySerializer(serializers.Serializer):
    merchant_id = serializers.UUIDField()
    name = serializers.CharField(max_length=120)
    scope = serializers.ChoiceField(choices=ApiKey.Scope.choices, default=ApiKey.Scope.LIVE)
    permissions = serializers.JSONField(required=False, default=list)
    expires_at = serializers.DateTimeField(required=False, allow_null=True)
    rate_limit_per_min = serializers.IntegerField(required=False, default=120)


class ApiKeyListView(generics.ListAPIView):
    serializer_class = ApiKeySerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("apikeys.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return ApiKey.objects.filter(merchant__organization__in=orgs).distinct()


class ApiKeyCreateView(APIView):
    """POST /developer/api-keys/ — generate a new key. Returned ONCE."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("apikeys.manage")]

    def post(self, request):
        ser = CreateApiKeySerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        orgs = Organization.objects.filter(members__user=request.user)
        from apps.merchants.models import Merchant
        merchant = Merchant.objects.filter(id=d["merchant_id"], organization__in=orgs).first()
        if not merchant:
            return Response({"error": {"code": "not_found", "message": "merchant not found"}}, status=404)
        # Validate requested permissions against the catalog.
        allowed = set(PERMISSIONS)
        requested = set(d.get("permissions") or [])
        invalid = requested - allowed
        if invalid:
            return Response({"error": {"code": "invalid_permissions",
                                        "message": f"Unknown permissions: {sorted(invalid)}"}}, status=400)
        raw_key = ApiKey.generate(d["scope"])
        api_key = ApiKey.objects.create(
            merchant=merchant, name=d["name"], key=raw_key,
            key_hash=ApiKey.hash(raw_key), scope=d["scope"],
            permissions=sorted(requested), expires_at=d.get("expires_at"),
            rate_limit_per_min=d.get("rate_limit_per_min", 120),
        )
        return Response(ApiKeySerializer(api_key).data, status=status.HTTP_201_CREATED)


class ApiKeyDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ApiKeySerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("apikeys.manage")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return ApiKey.objects.filter(merchant__organization__in=orgs).distinct()


class DeveloperOverviewView(APIView):
    """Quick overview for the developer portal landing page."""
    permission_classes = [IsAuthenticated, IsOrgMember]

    def get(self, request):
        orgs = Organization.objects.filter(members__user=request.user)
        keys = ApiKey.objects.filter(merchant__organization__in=orgs)
        return Response({
            "api_keys_count": keys.count(),
            "active_keys": keys.filter(is_active=True).count(),
            "permissions_catalog": sorted(PERMISSIONS),
        })
