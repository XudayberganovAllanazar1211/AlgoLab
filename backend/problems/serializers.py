from rest_framework import serializers

from .models import Problem, Tag


def difficulty_level(value):
    if value <= 1200:
        return "easy"
    if value <= 1900:
        return "medium"
    return "hard"


class TagSerializer(serializers.ModelSerializer):
    problem_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Tag
        fields = ["id", "name", "slug", "problem_count"]


class ProblemListSerializer(serializers.ModelSerializer):
    tags = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    solved_count = serializers.IntegerField(read_only=True, default=0)
    submission_count = serializers.IntegerField(read_only=True, default=0)
    acceptance_rate = serializers.SerializerMethodField()
    user_status = serializers.SerializerMethodField()

    class Meta:
        model = Problem
        fields = [
            "code", "title", "difficulty", "level", "tags", "solved_count", "submission_count",
            "acceptance_rate", "user_status", "created_at",
        ]

    def get_tags(self, obj):
        return [{"name": t.name, "slug": t.slug} for t in obj.tags.all()]

    def get_level(self, obj):
        return difficulty_level(obj.difficulty)

    def get_acceptance_rate(self, obj):
        total = getattr(obj, "submission_count", 0) or 0
        accepted = getattr(obj, "accepted_count", 0) or 0
        return round(100 * accepted / total, 1) if total else None

    def get_user_status(self, obj):
        if getattr(obj, "is_solved", False):
            return "solved"
        if getattr(obj, "is_attempted", False):
            return "attempted"
        return None


class ProblemDetailSerializer(ProblemListSerializer):
    samples = serializers.SerializerMethodField()
    author = serializers.SerializerMethodField()

    class Meta(ProblemListSerializer.Meta):
        fields = ProblemListSerializer.Meta.fields + [
            "statement", "input_spec", "output_spec", "constraints", "notes",
            "time_limit_ms", "memory_limit_mb", "checker", "samples", "author",
        ]

    def get_samples(self, obj):
        # Only tests explicitly marked as samples are ever serialised.
        return [{"input": t.input_data, "output": t.output_data} for t in obj.test_cases.filter(is_sample=True).order_by("order", "id")]

    def get_author(self, obj):
        return obj.author.username if obj.author else None
