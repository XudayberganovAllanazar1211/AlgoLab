from rest_framework import serializers

from .models import Announcement, Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "message", "link", "is_read", "created_at"]


class AnnouncementSerializer(serializers.ModelSerializer):
    contest_title = serializers.CharField(source="contest.title", default=None, read_only=True)

    class Meta:
        model = Announcement
        fields = ["id", "title", "body", "contest", "contest_title", "created_at"]
