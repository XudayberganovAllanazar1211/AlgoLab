from django.contrib import admin, messages

from .models import Announcement, Notification


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ["title", "contest", "is_published", "created_at"]
    list_filter = ["is_published", "contest"]
    search_fields = ["title", "body"]
    actions = ["notify_participants"]
    exclude = ["created_by"]

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    @admin.action(description="Musobaqa ishtirokchilariga bildirishnoma yuborish")
    def notify_participants(self, request, queryset):
        total = 0
        for ann in queryset.filter(contest__isnull=False, is_published=True):
            users = ann.contest.participants.values_list("user_id", flat=True).distinct()
            Notification.objects.bulk_create([
                Notification(user_id=uid, kind=Notification.KIND_ANNOUNCEMENT, title=ann.title,
                             message=ann.body[:500], link=f"/contests/{ann.contest_id}")
                for uid in users
            ])
            total += len(users)
        self.message_user(request, f"{total} ta bildirishnoma yuborildi.", messages.SUCCESS)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["user", "kind", "title", "is_read", "created_at"]
    list_filter = ["kind", "is_read"]
    search_fields = ["user__username", "title"]
