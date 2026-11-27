from django.contrib.auth import get_user_model
from django.db.models import Case, Count, IntegerField, Q, When
from rest_framework import generics, permissions

from accounts.serializers import UserBriefSerializer
from submissions.models import Verdict

User = get_user_model()


class RankingListView(generics.ListAPIView):
    """Global leaderboard: rated users first (by rating), then unrated users by problems solved."""

    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = (
            User.objects.filter(is_active=True)
            .select_related("profile")
            .annotate(
                solved=Count("submissions__problem", filter=Q(submissions__verdict=Verdict.AC), distinct=True),
                is_rated=Case(When(profile__rated_contests__gt=0, then=1), default=0, output_field=IntegerField()),
            )
        )
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(username__icontains=q)
        if self.request.query_params.get("rated") in ("1", "true"):
            qs = qs.filter(profile__rated_contests__gt=0)
        return qs.order_by("-is_rated", "-profile__rating", "-solved", "username")

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        offset = (self.paginator.page.number - 1) * self.paginator.get_page_size(request)
        rows = []
        for i, user in enumerate(page, start=1):
            brief = UserBriefSerializer(user, context={"request": request}).data
            rows.append({
                "position": offset + i,
                **brief,
                "full_name": user.profile.full_name,
                "max_rating": user.profile.max_rating if user.profile.rated_contests else None,
                "contests": user.profile.rated_contests,
                "solved": user.solved,
            })
        return self.get_paginated_response(rows)
