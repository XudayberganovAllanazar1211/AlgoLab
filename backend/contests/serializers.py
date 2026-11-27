from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from problems.models import Problem

from .models import Contest, ContestProblem


class ContestProblemInputSerializer(serializers.Serializer):
    problem = serializers.CharField()
    label = serializers.RegexField(r"^[A-Z][0-9]?$", error_messages={"invalid": "Belgi A, B, ... ko'rinishida bo'lishi kerak."})
    points = serializers.IntegerField(min_value=100, max_value=5000, default=500)


class ContestListSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    participant_count = serializers.IntegerField(read_only=True, default=0)
    problem_count = serializers.IntegerField(read_only=True, default=0)
    is_registered = serializers.BooleanField(read_only=True, default=False)
    duration_minutes = serializers.SerializerMethodField()

    class Meta:
        model = Contest
        fields = [
            "id", "title", "start_time", "end_time", "duration_minutes", "status", "is_rated", "is_public",
            "participant_count", "problem_count", "is_registered", "rating_applied",
        ]

    def get_status(self, obj):
        return obj.status

    def get_duration_minutes(self, obj):
        return int(obj.duration.total_seconds() // 60)


class ContestDetailSerializer(ContestListSerializer):
    description = serializers.CharField()
    problems = serializers.SerializerMethodField()
    participation = serializers.SerializerMethodField()
    server_time = serializers.SerializerMethodField()
    created_by = serializers.SerializerMethodField()

    class Meta(ContestListSerializer.Meta):
        fields = ContestListSerializer.Meta.fields + ["description", "problems", "participation", "server_time", "created_by"]

    def get_server_time(self, obj):
        return timezone.now()

    def get_created_by(self, obj):
        return obj.created_by.username if obj.created_by else None

    def get_problems(self, obj):
        user = self.context["request"].user
        if obj.status == Contest.STATUS_UPCOMING and not user.is_staff:
            return None  # problems stay secret until the contest starts
        from submissions.models import Submission, Verdict

        rows = []
        mine = {}
        if user.is_authenticated:
            for sub in Submission.objects.filter(contest=obj, user=user).values("problem_id", "verdict"):
                state = mine.get(sub["problem_id"])
                if sub["verdict"] == Verdict.AC:
                    mine[sub["problem_id"]] = "solved"
                elif state is None:
                    mine[sub["problem_id"]] = "attempted"
        for cp in obj.contest_problems.select_related("problem").order_by("label"):
            solved = obj.submissions.filter(problem=cp.problem, verdict=Verdict.AC).values("user").distinct().count()
            rows.append({
                "label": cp.label,
                "points": cp.points,
                "code": cp.problem.code,
                "title": cp.problem.title,
                "time_limit_ms": cp.problem.time_limit_ms,
                "memory_limit_mb": cp.problem.memory_limit_mb,
                "solved_count": solved,
                "user_status": mine.get(cp.problem_id),
            })
        return rows

    def get_participation(self, obj):
        user = self.context["request"].user
        if not user.is_authenticated:
            return None
        now = timezone.now()
        parts = list(obj.participants.filter(user=user).select_related("contest"))
        active = next((p for p in parts if p.is_active(now)), None)
        chosen = active or (parts[-1] if parts else None)
        if chosen is None:
            return None
        return {
            "is_virtual": chosen.is_virtual,
            "start_time": chosen.start_time,
            "end_time": chosen.end_time,
            "is_active": chosen.is_active(now),
        }


class ContestWriteSerializer(serializers.ModelSerializer):
    problems = ContestProblemInputSerializer(many=True, required=False)

    class Meta:
        model = Contest
        fields = ["title", "description", "start_time", "end_time", "is_public", "is_rated", "problems"]
        extra_kwargs = {"title": {"error_messages": {"blank": "Musobaqa nomini kiriting."}}}

    def validate(self, attrs):
        start = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end = attrs.get("end_time", getattr(self.instance, "end_time", None))
        if start and end:
            if end <= start:
                raise serializers.ValidationError({"end_time": "Tugash vaqti boshlanish vaqtidan keyin bo'lishi kerak."})
            if end - start > timedelta(days=14):
                raise serializers.ValidationError({"end_time": "Musobaqa davomiyligi 14 kundan oshmasligi kerak."})
            if end - start < timedelta(minutes=5):
                raise serializers.ValidationError({"end_time": "Musobaqa kamida 5 daqiqa davom etishi kerak."})
        problems = attrs.get("problems")
        if problems is not None:
            labels = [p["label"] for p in problems]
            codes = [p["problem"].upper() for p in problems]
            if len(set(labels)) != len(labels):
                raise serializers.ValidationError({"problems": "Masala belgilari takrorlanmasligi kerak."})
            if len(set(codes)) != len(codes):
                raise serializers.ValidationError({"problems": "Bitta masala ikki marta qo'shilgan."})
            found = {p.code.upper(): p for p in Problem.objects.filter(code__in=codes)}
            missing = [c for c in codes if c not in found]
            if missing:
                raise serializers.ValidationError({"problems": f"Masala topilmadi: {', '.join(missing)}"})
            for p in problems:
                p["problem_obj"] = found[p["problem"].upper()]
        if self.instance and self.instance.rating_applied and ("start_time" in attrs or "end_time" in attrs or problems is not None):
            raise serializers.ValidationError({"non_field_errors": "Reyting hisoblangan musobaqani o'zgartirib bo'lmaydi."})
        return attrs

    def _save_problems(self, contest, problems):
        if problems is None:
            return
        contest.contest_problems.all().delete()
        ContestProblem.objects.bulk_create([
            ContestProblem(contest=contest, problem=p["problem_obj"], label=p["label"], points=p["points"])
            for p in problems
        ])

    @transaction.atomic
    def create(self, validated_data):
        problems = validated_data.pop("problems", [])
        contest = Contest.objects.create(created_by=self.context["request"].user, **validated_data)
        self._save_problems(contest, problems)
        return contest

    @transaction.atomic
    def update(self, instance, validated_data):
        problems = validated_data.pop("problems", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        self._save_problems(instance, problems)
        from .scoring import recompute_standings

        recompute_standings(instance)
        return instance
