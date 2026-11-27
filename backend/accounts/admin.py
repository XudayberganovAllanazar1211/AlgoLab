from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, UserProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name = "profil"
    # Ratings are calculated from contest results only; never edited by hand.
    readonly_fields = ["rating", "max_rating", "rated_contests"]
    fields = ["full_name", "bio", "country", "city", "organization", "avatar", "show_submissions_publicly",
              "rating", "max_rating", "rated_contests"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]
    list_display = ["username", "email", "rating", "is_staff", "is_active", "date_joined"]
    list_filter = ["is_staff", "is_superuser", "is_active"]
    search_fields = ["username", "email"]
    ordering = ["-date_joined"]

    @admin.display(description="reyting", ordering="profile__rating")
    def rating(self, obj):
        return obj.profile.rating if hasattr(obj, "profile") else None


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "rating", "max_rating", "rated_contests", "country"]
    search_fields = ["user__username", "full_name"]
    readonly_fields = ["user", "rating", "max_rating", "rated_contests"]
