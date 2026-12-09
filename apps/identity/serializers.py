"""Identity serializers + token issuance."""
from __future__ import annotations

from django.contrib.auth import authenticate
from rest_framework import serializers

from apps.identity.models import User
from apps.identity.authentication import jwt_encode


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "is_platform_admin", "mfa_enabled", "date_joined"]
        read_only_fields = ["id", "is_platform_admin", "date_joined"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(required=True, max_length=200)

    class Meta:
        model = User
        fields = ["email", "full_name", "password", "username"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        email = validated_data["email"]
        username = validated_data.pop("username", email)
        user = User(username=username, email=email, full_name=validated_data.get("full_name", ""))
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get("request"),
            username=attrs["email"],
            password=attrs["password"],
        )
        if not user or not user.is_active:
            raise serializers.ValidationError("Invalid credentials")
        return {"user": user}


class TokenPairSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    token_type = serializers.CharField(default="Bearer")
    expires_in = serializers.IntegerField()


def issue_token_pair(user: User) -> dict:
    access = jwt_encode({"sub": str(user.id), "type": "access", "email": user.email}, ttl_seconds=3600)
    refresh = jwt_encode({"sub": str(user.id), "type": "refresh", "email": user.email}, ttl_seconds=60 * 60 * 24 * 7)
    return {"access": access, "refresh": refresh, "token_type": "Bearer", "expires_in": 3600}
