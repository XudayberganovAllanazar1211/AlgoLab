from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from contests.models import Contest
from contests.scoring import participant_for_submission
from problems.models import Problem

from .models import CustomRun, Language, Submission
from .visibility import can_view_source


def _brief(user, request):
    from accounts.serializers import UserBriefSerializer

    return UserBriefSerializer(user, context={"request": request}).data


class SubmissionListSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    problem = serializers.SerializerMethodField()
    language_label = serializers.CharField(source="get_language_display", read_only=True)
    verdict_label = serializers.CharField(source="get_verdict_display", read_only=True)
    contest_problem_label = serializers.SerializerMethodField()

    class Meta:
        model = Submission
        fields = [
            "id", "user", "problem", "contest", "contest_problem_label", "language", "language_label",
            "verdict", "verdict_label", "time_ms", "memory_kb", "failed_test", "tests_passed", "tests_total",
            "created_at",
        ]

    def get_user(self, obj):
        return _brief(obj.user, self.context.get("request"))

    def get_problem(self, obj):
        return {"code": obj.problem.code, "title": obj.problem.title}

    def get_contest_problem_label(self, obj):
        labels = self.context.get("contest_labels") or {}
        return labels.get((obj.contest_id, obj.problem_id))


class SubmissionDetailSerializer(SubmissionListSerializer):
    source_code = serializers.SerializerMethodField()
    source_visible = serializers.SerializerMethodField()
    compile_output = serializers.SerializerMethodField()
    results = serializers.SerializerMethodField()
    judged_at = serializers.DateTimeField(read_only=True)

    class Meta(SubmissionListSerializer.Meta):
        fields = SubmissionListSerializer.Meta.fields + ["source_code", "source_visible", "compile_output", "results", "judged_at"]

    def _can_view(self, obj):
        cache = self.context.setdefault("_can_view", {})
        if obj.pk not in cache:
            cache[obj.pk] = can_view_source(obj, self.context["request"].user)
        return cache[obj.pk]

    def get_source_visible(self, obj):
        return self._can_view(obj)

    def get_source_code(self, obj):
        return obj.source_code if self._can_view(obj) else None

    def get_compile_output(self, obj):
        return obj.compile_output if self._can_view(obj) else None

    def get_results(self, obj):
        # Public, safe information only: never test input or expected output.
        return [
            {"test": r.test_number, "verdict": r.verdict, "time_ms": r.time_ms, "memory_kb": r.memory_kb}
            for r in obj.results.all()
        ]


def _validate_source(value):
    if not value or not value.strip():
        raise serializers.ValidationError("Kod bo'sh bo'lishi mumkin emas.")
    if len(value.encode("utf-8")) > settings.MAX_SOURCE_BYTES:
        raise serializers.ValidationError(f"Kod hajmi {settings.MAX_SOURCE_BYTES // 1024} KB dan oshmasligi kerak.")
    if "\x00" in value:
        raise serializers.ValidationError("Kod noto'g'ri belgilarni o'z ichiga oladi.")
    return value


class SubmissionCreateSerializer(serializers.Serializer):
    problem = serializers.CharField(error_messages={"required": "Masala ko'rsatilmagan."})
    language = serializers.ChoiceField(choices=Language.choices, error_messages={"invalid_choice": "Bu dasturlash tili qo'llab-quvvatlanmaydi."})
    source_code = serializers.CharField(trim_whitespace=False, allow_blank=True, error_messages={"required": "Kod yuborilmadi."})
    contest = serializers.IntegerField(required=False, allow_null=True)

    def validate_source_code(self, value):
        return _validate_source(value)

    def validate(self, attrs):
        user = self.context["request"].user
        now = timezone.now()
        try:
            problem = Problem.objects.get(code__iexact=attrs["problem"])
        except Problem.DoesNotExist:
            raise serializers.ValidationError({"problem": "Masala topilmadi."})

        participant = None
        contest_id = attrs.get("contest")
        if contest_id:
            contest = Contest.objects.filter(pk=contest_id).first()
            if contest is None or not contest.contest_problems.filter(problem=problem).exists():
                raise serializers.ValidationError({"contest": "Bu masala ushbu musobaqaga tegishli emas."})
            participant = participant_for_submission(user, contest, now)
            if participant is None:
                if now < contest.start_time:
                    raise serializers.ValidationError({"contest": "Musobaqa hali boshlanmagan."})
                if contest.end_time <= now and not contest.participants.filter(user=user, is_virtual=True).exists():
                    raise serializers.ValidationError({"contest": "Musobaqa tugagan. Masalani amaliyot rejimida yuboring."})
                if contest.participants.filter(user=user).exists():
                    raise serializers.ValidationError({"contest": "Sizning ishtirok vaqtingiz tugagan."})
                raise serializers.ValidationError({"contest": "Avval musobaqada ro'yxatdan o'ting."})
            attrs["contest_obj"] = contest
        elif not (user.is_staff or Problem.objects.visible().filter(pk=problem.pk).exists()):
            raise serializers.ValidationError({"problem": "Masala topilmadi."})

        if not problem.test_cases.exists():
            raise serializers.ValidationError({"problem": "Bu masala uchun testlar hali qo'shilmagan."})
        attrs["problem_obj"] = problem
        attrs["participant"] = participant
        return attrs

    def create(self, validated_data):
        return Submission.objects.create(
            user=self.context["request"].user,
            problem=validated_data["problem_obj"],
            contest=validated_data.get("contest_obj"),
            participant=validated_data["participant"],
            language=validated_data["language"],
            source_code=validated_data["source_code"],
        )


class CustomRunCreateSerializer(serializers.Serializer):
    language = serializers.ChoiceField(choices=Language.choices, error_messages={"invalid_choice": "Bu dasturlash tili qo'llab-quvvatlanmaydi."})
    source_code = serializers.CharField(trim_whitespace=False, allow_blank=True)
    input_data = serializers.CharField(trim_whitespace=False, allow_blank=True, required=False, default="")
    problem = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate_source_code(self, value):
        return _validate_source(value)

    def validate_input_data(self, value):
        if len(value.encode("utf-8")) > settings.MAX_CUSTOM_INPUT_BYTES:
            raise serializers.ValidationError("Kirish ma'lumotlari 1 MB dan oshmasligi kerak.")
        return value

    def create(self, validated_data):
        problem = None
        code = validated_data.get("problem")
        if code:
            problem = Problem.objects.filter(code__iexact=code).first()
        return CustomRun.objects.create(
            user=self.context["request"].user,
            problem=problem,
            language=validated_data["language"],
            source_code=validated_data["source_code"],
            input_data=validated_data.get("input_data", ""),
            time_limit_ms=min(problem.time_limit_ms * 2, 5000) if problem else 2000,
            memory_limit_mb=problem.memory_limit_mb if problem else 256,
        )


class CustomRunSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = CustomRun
        fields = [
            "id", "language", "status", "status_label", "stdout", "stderr", "compile_output", "exit_code",
            "time_ms", "memory_kb", "time_limit_ms", "memory_limit_mb", "created_at", "finished_at",
        ]
