from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Lead, Note, ActivityLog

User = get_user_model()


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Adds role/email claims to the JWT so the frontend can render the
    right UI without a second round trip."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["email"] = user.email
        token["full_name"] = user.full_name
        return token


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role"]


class NoteSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Note
        fields = ["id", "lead", "author", "content", "created_at"]
        read_only_fields = ["lead", "author", "created_at"]


class ActivityLogSerializer(serializers.ModelSerializer):
    actor = UserSerializer(read_only=True)

    class Meta:
        model = ActivityLog
        fields = ["id", "action", "detail", "actor", "created_at"]


class LeadSerializer(serializers.ModelSerializer):
    assigned_to = UserSerializer(read_only=True)
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source="assigned_to", write_only=True,
        required=False, allow_null=True,
    )
    notes = NoteSerializer(many=True, read_only=True)
    activity = ActivityLogSerializer(many=True, read_only=True)

    class Meta:
        model = Lead
        fields = [
            "id", "full_name", "email", "phone", "company", "message",
            "status", "assigned_to", "assigned_to_id",
            "notes", "activity", "created_at", "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def validate(self, attrs):
        """Members may not reassign a lead to someone else — only admins can."""
        request = self.context["request"]
        if "assigned_to" in attrs and not request.user.is_admin:
            raise serializers.ValidationError(
                {"assigned_to_id": "Only admins can assign or reassign leads."}
            )
        return attrs


class LeadListSerializer(serializers.ModelSerializer):
    """Lighter serializer for the list endpoint — avoids sending every
    note/activity row for every row in a paginated table."""

    assigned_to = UserSerializer(read_only=True)

    class Meta:
        model = Lead
        fields = [
            "id", "full_name", "email", "company", "status",
            "assigned_to", "created_at", "updated_at",
        ]


class PublicLeadCaptureSerializer(serializers.ModelSerializer):
    """Used only by the unauthenticated public capture endpoint. Status and
    assignment are never accepted from the public form."""

    class Meta:
        model = Lead
        fields = ["full_name", "email", "phone", "company", "message"]
