from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from contests.models import ContestParticipant
from rankings.models import RatingHistory
from submissions.models import Language, Submission, Verdict
from submissions.serializers import SubmissionListSerializer
from submissions.visibility import visible_submissions

from .serializers import (
    AvatarSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    MeSerializer,
    MeUpdateSerializer,
    RegisterSerializer,
    UserBriefSerializer,
    avatar_url,
)

User = get_user_model()


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"
    throttle_classes = [ScopedRateThrottle]  # brute-force protection

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"user": MeSerializer(user, context={"request": request}).data, **tokens_for(user)},
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_scope = "auth"
    throttle_classes = [ScopedRateThrottle]  # brute-force protection


class RefreshView(TokenRefreshView):
    pass


class LogoutView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        token = request.data.get("refresh")
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass  # already invalid/expired: logging out is still successful
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        serializer = MeUpdateSerializer(instance=request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        request.user.refresh_from_db()
        return Response(MeSerializer(request.user, context={"request": request}).data)


class AvatarView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = AvatarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = request.user.profile
        if profile.avatar:
            profile.avatar.delete(save=False)
        profile.avatar = serializer.validated_data["avatar"]
        profile.save(update_fields=["avatar"])
        return Response({"avatar": avatar_url(profile, request)})

    def delete(self, request):
        profile = request.user.profile
        if profile.avatar:
            profile.avatar.delete(save=False)
            profile.avatar = ""
            profile.save(update_fields=["avatar"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        # Old tokens keep working until they expire; issue fresh ones for this client.
        return Response({"detail": "Parol muvaffaqiyatli o'zgartirildi.", **tokens_for(request.user)})


class UserProfileView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, username):
        user = get_object_or_404(User.objects.select_related("profile"), username__iexact=username, is_active=True)
        profile = user.profile
        all_subs = Submission.objects.filter(user=user)
        # Submissions in still-running contests are excluded from public stats.
        visible = visible_submissions(all_subs, request.user)

        verdicts = {row["verdict"]: row["n"] for row in visible.values("verdict").annotate(n=Count("id"))}
        languages = {row["language"]: row["n"] for row in visible.values("language").annotate(n=Count("id"))}
        solved_codes = list(
            visible.filter(verdict=Verdict.AC).values_list("problem__code", flat=True).distinct().order_by("problem__code")
        )
        attempted = visible.values("problem").distinct().count()
        history = [
            {
                "contest_id": h.contest_id,
                "contest_title": h.contest.title,
                "rank": h.rank,
                "old_rating": h.old_rating,
                "new_rating": h.new_rating,
                "delta": h.delta,
                "date": h.contest.end_time,
            }
            for h in RatingHistory.objects.filter(user=user).select_related("contest").order_by("contest__end_time")
        ]
        participations = (
            ContestParticipant.objects.filter(user=user)
            .select_related("contest", "standing")
            .order_by("-contest__start_time")[:20]
        )
        contests = [
            {
                "contest_id": p.contest_id,
                "title": p.contest.title,
                "start_time": p.contest.start_time,
                "is_virtual": p.is_virtual,
                "rank": getattr(getattr(p, "standing", None), "rank", None),
                "score": getattr(getattr(p, "standing", None), "score", None),
                "solved": getattr(getattr(p, "standing", None), "solved", None),
            }
            for p in participations
        ]
        recent = SubmissionListSerializer(
            visible.select_related("user__profile", "problem")[:10], many=True, context={"request": request}
        ).data
        title, key = profile.rank
        return Response(
            {
                "username": user.username,
                "full_name": profile.full_name,
                "bio": profile.bio,
                "country": profile.country,
                "city": profile.city,
                "organization": profile.organization,
                "avatar": avatar_url(profile, request),
                "date_joined": user.date_joined,
                "last_login": user.last_login,
                "is_staff": user.is_staff,
                "rating": profile.rating,
                "max_rating": profile.max_rating,
                "rated_contests": profile.rated_contests,
                "rank": title,
                "rank_key": key,
                "stats": {
                    "solved": len(solved_codes),
                    "attempted": attempted,
                    "submissions": sum(verdicts.values()),
                    "accepted": verdicts.get(Verdict.AC, 0),
                    "by_verdict": verdicts,
                    "by_language": {Language(k).label: v for k, v in languages.items() if k in Language.values},
                    "contests": ContestParticipant.objects.filter(user=user, is_virtual=False).count(),
                },
                "solved_problems": solved_codes,
                "rating_history": history,
                "contests": contests,
                "recent_submissions": recent,
            }
        )


class UserSearchView(generics.ListAPIView):
    """Small helper for autocomplete in filters."""

    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        q = self.request.query_params.get("q", "").strip()
        if len(q) < 2:
            return User.objects.none()
        return User.objects.filter(Q(username__icontains=q), is_active=True).select_related("profile").order_by("username")[:10]

    def list(self, request, *args, **kwargs):
        data = [UserBriefSerializer(u, context={"request": request}).data for u in self.get_queryset()]
        return Response(data)
