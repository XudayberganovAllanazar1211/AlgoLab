from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import UserBriefSerializer
from contests.models import Contest
from problems.models import Problem, Tag
from problems.serializers import difficulty_level
from submissions.models import Submission, Verdict

User = get_user_model()


class HomeStatsView(APIView):
    """Everything the public homepage needs, cached briefly."""

    permission_classes = [permissions.AllowAny]
    CACHE_KEY = "home-stats-v1"

    def get(self, request):
        data = cache.get(self.CACHE_KEY)
        if data is None:
            data = self._build(request)
            cache.set(self.CACHE_KEY, data, 30)
        return Response(data)

    def _build(self, request):
        now = timezone.now()
        visible = Problem.objects.visible()
        recent = visible.prefetch_related("tags").order_by("-created_at", "-code")[:6]
        upcoming = (
            Contest.objects.filter(is_public=True, end_time__gt=now)
            .annotate(participant_count=Count("participants", filter=Q(participants__is_virtual=False)))
            .order_by("start_time")[:4]
        )
        tags = (
            Tag.objects.annotate(n=Count("problems", filter=Q(problems__in=visible.values("pk")), distinct=True))
            .filter(n__gt=0)
            .order_by("-n", "name")[:10]
        )
        top = (
            User.objects.filter(is_active=True, profile__rated_contests__gt=0)
            .select_related("profile")
            .order_by("-profile__rating")[:5]
        )
        return {
            "stats": {
                "problems": visible.count(),
                "users": User.objects.filter(is_active=True).count(),
                "submissions": Submission.objects.count(),
                "accepted": Submission.objects.filter(verdict=Verdict.AC).count(),
                "contests": Contest.objects.filter(is_public=True).count(),
            },
            "recent_problems": [
                {
                    "code": p.code,
                    "title": p.title,
                    "difficulty": p.difficulty,
                    "level": difficulty_level(p.difficulty),
                    "tags": [t.name for t in p.tags.all()],
                    "created_at": p.created_at,
                }
                for p in recent
            ],
            "upcoming_contests": [
                {
                    "id": c.id,
                    "title": c.title,
                    "start_time": c.start_time,
                    "end_time": c.end_time,
                    "status": c.status_at(now),
                    "participant_count": c.participant_count,
                    "is_rated": c.is_rated,
                }
                for c in upcoming
            ],
            "popular_tags": [{"name": t.name, "slug": t.slug, "count": t.n} for t in tags],
            "top_users": [UserBriefSerializer(u, context={"request": request}).data for u in top],
        }


class HealthView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            db_ok = True
        except Exception:  # noqa: BLE001
            db_ok = False
        return Response(
            {"status": "ok" if db_ok else "degraded", "database": "ok" if db_ok else "error", "time": timezone.now()},
            status=200 if db_ok else 503,
        )
