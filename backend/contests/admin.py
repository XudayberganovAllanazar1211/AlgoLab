from django.contrib import admin, messages

from rankings.rating import RatingError, apply_contest_ratings

from .models import Contest, ContestParticipant, ContestProblem, ContestStanding
from .scoring import recompute_standings


class ContestProblemInline(admin.TabularInline):
    model = ContestProblem
    extra = 1
    autocomplete_fields = ["problem"]


@admin.register(Contest)
class ContestAdmin(admin.ModelAdmin):
    list_display = ["title", "start_time", "end_time", "status_label", "is_public", "is_rated", "rating_applied", "participant_count"]
    list_filter = ["is_public", "is_rated", "rating_applied"]
    search_fields = ["title"]
    inlines = [ContestProblemInline]
    readonly_fields = ["rating_applied", "created_at"]
    actions = ["apply_ratings", "recompute"]

    @admin.display(description="holat")
    def status_label(self, obj):
        return {"upcoming": "Kutilmoqda", "running": "Davom etmoqda", "finished": "Tugagan"}[obj.status]

    @admin.display(description="ishtirokchilar")
    def participant_count(self, obj):
        return obj.participants.filter(is_virtual=False).count()

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        recompute_standings(form.instance)

    @admin.action(description="Reytingni hisoblash (tugagan musobaqalar)")
    def apply_ratings(self, request, queryset):
        for contest in queryset:
            try:
                n = apply_contest_ratings(contest)
                self.message_user(request, f"{contest}: {n} ta ishtirokchi reytingi yangilandi.", messages.SUCCESS)
            except RatingError as exc:
                self.message_user(request, f"{contest}: {exc}", messages.WARNING)

    @admin.action(description="Natijalar jadvalini qayta hisoblash")
    def recompute(self, request, queryset):
        for contest in queryset:
            recompute_standings(contest)
        self.message_user(request, "Natijalar jadvali yangilandi.", messages.SUCCESS)


@admin.register(ContestParticipant)
class ContestParticipantAdmin(admin.ModelAdmin):
    list_display = ["user", "contest", "is_virtual", "start_time", "registered_at"]
    list_filter = ["is_virtual", "contest"]
    search_fields = ["user__username", "contest__title"]
    autocomplete_fields = ["user", "contest"]


@admin.register(ContestStanding)
class ContestStandingAdmin(admin.ModelAdmin):
    list_display = ["contest", "participant", "rank", "score", "penalty", "solved"]
    list_filter = ["contest"]
    readonly_fields = ["participant", "contest", "score", "penalty", "solved", "rank", "problem_results"]

    def has_add_permission(self, request):
        return False
