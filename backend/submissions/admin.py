from django.contrib import admin, messages
from django.db import transaction

from .models import CustomRun, Submission, SubmissionResult, Verdict
from .queue import enqueue


class SubmissionResultInline(admin.TabularInline):
    model = SubmissionResult
    extra = 0
    can_delete = False
    readonly_fields = ["test_number", "test_case", "verdict", "time_ms", "memory_kb"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "problem", "contest", "language", "verdict", "time_ms", "memory_kb", "created_at"]
    list_filter = ["verdict", "language", "contest"]
    search_fields = ["user__username", "problem__code", "problem__title"]
    list_select_related = ["user", "problem", "contest"]
    readonly_fields = [
        "user", "problem", "contest", "participant", "language", "source_code", "verdict", "time_ms", "memory_kb",
        "failed_test", "tests_passed", "tests_total", "compile_output", "error_message", "created_at",
        "judging_started_at", "judged_at",
    ]
    inlines = [SubmissionResultInline]
    actions = ["rejudge"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Tanlangan yuborishlarni qayta tekshirish")
    def rejudge(self, request, queryset):
        ids = list(queryset.values_list("id", flat=True))
        with transaction.atomic():
            SubmissionResult.objects.filter(submission_id__in=ids).delete()
            queryset.update(verdict=Verdict.PENDING, judging_started_at=None, judged_at=None, time_ms=None,
                            memory_kb=None, failed_test=None, tests_passed=0, compile_output="", error_message="")
            transaction.on_commit(lambda: [enqueue("submission", pk) for pk in ids])
        self.message_user(request, f"{len(ids)} ta yuborish qayta tekshirish navbatiga qo'yildi.", messages.SUCCESS)


@admin.register(CustomRun)
class CustomRunAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "language", "status", "time_ms", "memory_kb", "created_at"]
    list_filter = ["status", "language"]
    search_fields = ["user__username"]
    readonly_fields = [f.name for f in CustomRun._meta.fields]

    def has_add_permission(self, request):
        return False
