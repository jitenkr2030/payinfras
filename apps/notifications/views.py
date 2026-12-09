"""Notifications serializers + views + urls."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "user", "channel", "subject", "body", "recipient",
                  "status", "created_at", "sent_at"]
        read_only_fields = ["id", "user", "status", "sent_at", "created_at"]


class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)
