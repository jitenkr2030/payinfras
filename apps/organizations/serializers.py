"""Organizations serializers."""
from __future__ import annotations

from rest_framework import serializers

from apps.identity.models import UserRole
from apps.identity.serializers import UserSerializer

from .models import Organization, OrganizationMember


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = [
            "id", "name", "legal_name", "website", "country",
            "primary_currency", "tax_id", "verification_status",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "verification_status", "created_at", "updated_at"]


class OrganizationMemberSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    role = serializers.ChoiceField(choices=UserRole.choices)
    user_email = serializers.EmailField(write_only=True, required=True)

    class Meta:
        model = OrganizationMember
        fields = ["id", "user", "role", "user_email", "is_active", "joined_at"]
        read_only_fields = ["id", "user", "joined_at"]

    def create(self, validated_data):
        from apps.identity.models import User
        email = validated_data.pop("user_email")
        user, _ = User.objects.get_or_create(email=email, defaults={"username": email})
        org = self.context["organization"]
        member, _ = OrganizationMember.objects.update_or_create(
            organization=org, user=user,
            defaults={"role": validated_data.get("role", UserRole.DEVELOPER)},
        )
        return member
