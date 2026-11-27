from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.response import Response

from submissions.models import Submission, Verdict

from .models import Problem, Tag
from .serializers import ProblemDetailSerializer, ProblemListSerializer, TagSerializer

ORDERINGS = {
    "code": ("code",),
    "-code": ("-code",),
    "difficulty": ("difficulty", "code"),
    "-difficulty": ("-difficulty", "code"),
    "popularity": ("-solved_count", "code"),
    "-popularity": ("solved_count", "code"),
    "newest": ("-created_at", "-code"),
}


def annotate_problems(qs, user):
    qs = qs.annotate(
        solved_count=Count("submissions__user", filter=Q(submissions__verdict=Verdict.AC), distinct=True),
        submission_count=Count("submissions", filter=~Q(submissions__verdict__in=[Verdict.PENDING, Verdict.RUNNING]), distinct=True),
        accepted_count=Count("submissions", filter=Q(submissions__verdict=Verdict.AC), distinct=True),
    )
    if user and user.is_authenticated:
        mine = Submission.objects.filter(problem=OuterRef("pk"), user=user)
        qs = qs.annotate(is_solved=Exists(mine.filter(verdict=Verdict.AC)), is_attempted=Exists(mine))
    return qs


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class ProblemListView(generics.ListAPIView):
    serializer_class = ProblemListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        params = self.request.query_params
        user = self.request.user
        qs = Problem.objects.visible().prefetch_related("tags")

        q = params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(title__icontains=q))
        dmin, dmax = _int(params.get("difficulty_min")), _int(params.get("difficulty_max"))
        if dmin is not None:
            qs = qs.filter(difficulty__gte=dmin)
        if dmax is not None:
            qs = qs.filter(difficulty__lte=dmax)
        level = params.get("level")
        if level == "easy":
            qs = qs.filter(difficulty__lte=1200)
        elif level == "medium":
            qs = qs.filter(difficulty__gt=1200, difficulty__lte=1900)
        elif level == "hard":
            qs = qs.filter(difficulty__gt=1900)
        for slug in [s for s in params.get("tags", "").split(",") if s]:
            qs = qs.filter(tags__slug=slug)

        qs = annotate_problems(qs, user)
        status = params.get("status")
        if user.is_authenticated:
            if status == "solved":
                qs = qs.filter(is_solved=True)
            elif status == "unsolved":
                qs = qs.filter(is_solved=False)
            elif status == "attempted":
                qs = qs.filter(is_attempted=True, is_solved=False)
        return qs.order_by(*ORDERINGS.get(params.get("ordering", "code"), ("code",)))


class ProblemDetailView(generics.RetrieveAPIView):
    serializer_class = ProblemDetailSerializer
    permission_classes = [permissions.AllowAny]

    def get_object(self):
        base = Problem.objects.all() if self.request.user.is_staff else Problem.objects.visible()
        qs = annotate_problems(base.select_related("author").prefetch_related("tags"), self.request.user)
        return get_object_or_404(qs, code__iexact=self.kwargs["code"])


class TagListView(generics.ListAPIView):
    serializer_class = TagSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        visible = Problem.objects.visible().values("pk")
        return Tag.objects.annotate(problem_count=Count("problems", filter=Q(problems__in=visible), distinct=True)).order_by("name")

    def list(self, request, *args, **kwargs):
        return Response(TagSerializer(self.get_queryset(), many=True).data)
