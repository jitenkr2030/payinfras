"""Read-only payment method views."""
from rest_framework import generics, permissions, serializers

from apps.organizations.models import Organization
from apps.providers.models import Provider, ProviderAccount

from .models import PaymentMethod


class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = ["id", "code", "display_name", "is_active", "countries"]


class PaymentMethodListView(generics.ListAPIView):
    serializer_class = PaymentMethodSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = PaymentMethod.objects.filter(is_active=True)


class SupportedMethodMatrixSerializer(serializers.Serializer):
    provider_code = serializers.CharField()
    provider_display_name = serializers.CharField()
    supported_methods = serializers.ListField(child=serializers.CharField())


class SupportedMatrixView(generics.ListAPIView):
    """Show which payment methods each connected provider supports."""

    serializer_class = SupportedMethodMatrixSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Provider.objects.filter(is_active=True)

    def list(self, request, *args, **kwargs):
        rows = []
        for p in self.get_queryset():
            rows.append({
                "provider_code": p.code,
                "provider_display_name": p.display_name,
                "supported_methods": p.supported_payment_methods or [],
            })
        return Response_safe(rows)


def Response_safe(data):
    from rest_framework.response import Response
    return Response(data)
