"""Team serializers."""
from rest_framework import serializers

from .models import Team, TeamMembership


class TeamSerializer(serializers.ModelSerializer):
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = ["id", "organization", "name", "description", "member_count", "created_at"]
        read_only_fields = ["id", "organization", "created_at"]

    def get_member_count(self, obj):
        return obj.memberships.count()


class TeamMembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = TeamMembership
        fields = ["id", "team", "user", "user_email", "is_team_lead", "joined_at"]
        read_only_fields = ["id", "team", "user_email", "joined_at"]
