from django.contrib import admin

from .models import RatingHistory


@admin.register(RatingHistory)
class RatingHistoryAdmin(admin.ModelAdmin):
    list_display = ["user", "contest", "rank", "old_rating", "new_rating", "created_at"]
    list_filter = ["contest"]
    search_fields = ["user__username"]
    readonly_fields = ["user", "contest", "rank", "old_rating", "new_rating", "created_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
