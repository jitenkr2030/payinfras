"""Identity views: register, login, refresh, me, rotate."""
from __future__ import annotations

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.authentication import jwt_decode
from apps.identity.models import User
from apps.identity.serializers import (
    LoginSerializer, RegisterSerializer, TokenPairSerializer, UserSerializer,
    issue_token_pair,
)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = issue_token_pair(user)
        return Response(
            {"user": UserSerializer(user).data, **tokens},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        tokens = issue_token_pair(user)
        return Response({"user": UserSerializer(user).data, **tokens})


class RefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"error": {"code": "missing_refresh", "message": "refresh required"}},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            payload = jwt_decode(refresh_token)
        except Exception:
            return Response({"error": {"code": "invalid_token", "message": "Invalid refresh token"}},
                            status=status.HTTP_401_UNAUTHORIZED)
        if payload.get("type") != "refresh":
            return Response({"error": {"code": "wrong_token_type", "message": "Not a refresh token"}},
                            status=status.HTTP_401_UNAUTHORIZED)
        try:
            user = User.objects.get(pk=payload["sub"])
        except User.DoesNotExist:
            return Response({"error": {"code": "user_not_found", "message": "User not found"}},
                            status=status.HTTP_401_UNAUTHORIZED)
        tokens = issue_token_pair(user)
        return Response(tokens)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)
