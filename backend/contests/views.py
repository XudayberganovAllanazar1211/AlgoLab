from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.serializers import UserBriefSerializer
from core.permissions import IsStaffOrReadOnly
from notifications.models import Notification
from problems.serializers import ProblemDetailSerializer
from problems.views import annotate_problems
from rankings.rating import RatingError, apply_contest_ratings
from submissions.models import Submission

from .models import Contest, ContestParticipant, ContestStanding
from .scoring import recompute_standings
from .serializers import ContestDetailSerializer, ContestListSerializer, ContestWriteSerializer


class ContestViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_serializer_class(self):
        if self.action in ("create", "partial_update", "update"):
            return ContestWriteSerializer
        if self.action == "retrieve":
            return ContestDetailSerializer
        return ContestListSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Contest.objects.select_related("created_by").annotate(
            participant_count=Count("participants", filter=Q(participants__is_virtual=False), distinct=True),
            problem_count=Count("contest_problems", distinct=True),
        )
        if not user.is_staff:
            qs = qs.filter(is_public=True)
        if user.is_authenticated:
            qs = qs.annotate(is_registered=Exists(ContestParticipant.objects.filter(contest=OuterRef("pk"), user=user, is_virtual=False)))
        now = timezone.now()
        state = self.request.query_params.get("status")
        if state == "upcoming":
            qs = qs.filter(start_time__gt=now).order_by("start_time")
        elif state == "running":
            qs = qs.filter(start_time__lte=now, end_time__gt=now).order_by("end_time")
        elif state == "finished":
            qs = qs.filter(end_time__lte=now).order_by("-start_time")
        return qs

    def create(self, request, *args, **kwargs):
        serializer = ContestWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        contest = serializer.save()
        return Response(ContestDetailSerializer(self.get_queryset().get(pk=contest.pk), context={"request": request}).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        contest = self.get_object()
        serializer = ContestWriteSerializer(contest, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ContestDetailSerializer(self.get_queryset().get(pk=contest.pk), context={"request": request}).data)

    def destroy(self, request, *args, **kwargs):
        contest = self.get_object()
        if contest.submissions.exists():
            raise ValidationError({"non_field_errors": "Yuborishlari bor musobaqani o'chirib bo'lmaydi."})
        contest.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # --- participation ----------------------------------------------------

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def join(self, request, pk=None):
        contest = self.get_object()
        if contest.status == Contest.STATUS_FINISHED:
            raise ValidationError({"non_field_errors": "Musobaqa tugagan. Virtual ishtirok etishingiz mumkin."})
        try:
            with transaction.atomic():
                ContestParticipant.objects.create(contest=contest, user=request.user, is_virtual=False, start_time=contest.start_time)
        except IntegrityError:
            raise ValidationError({"non_field_errors": "Siz allaqachon ro'yxatdan o'tgansiz."})
        Notification.objects.create(
            user=request.user, kind=Notification.KIND_CONTEST, title="Musobaqaga ro'yxatdan o'tdingiz",
            message=f"\"{contest.title}\" musobaqasiga muvaffaqiyatli ro'yxatdan o'tdingiz.", link=f"/contests/{contest.pk}",
        )
        recompute_standings(contest)
        return Response({"detail": "Ro'yxatdan o'tdingiz."}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def leave(self, request, pk=None):
        contest = self.get_object()
        if contest.status != Contest.STATUS_UPCOMING:
            raise ValidationError({"non_field_errors": "Faqat boshlanmagan musobaqadan chiqish mumkin."})
        deleted, _ = ContestParticipant.objects.filter(contest=contest, user=request.user, is_virtual=False).delete()
        if not deleted:
            raise ValidationError({"non_field_errors": "Siz bu musobaqada ro'yxatdan o'tmagansiz."})
        return Response({"detail": "Ro'yxatdan chiqdingiz."})

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def virtual(self, request, pk=None):
        contest = self.get_object()
        if contest.status != Contest.STATUS_FINISHED:
            raise ValidationError({"non_field_errors": "Virtual ishtirok faqat tugagan musobaqalar uchun mavjud."})
        if Submission.objects.filter(contest=contest, user=request.user, participant__is_virtual=False).exists():
            raise ValidationError({"non_field_errors": "Siz bu musobaqada rasmiy qatnashgansiz."})
        try:
            with transaction.atomic():
                ContestParticipant.objects.create(contest=contest, user=request.user, is_virtual=True, start_time=timezone.now())
        except IntegrityError:
            raise ValidationError({"non_field_errors": "Siz bu musobaqada virtual qatnashgansiz."})
        recompute_standings(contest)
        return Response({"detail": "Virtual ishtirok boshlandi."}, status=status.HTTP_201_CREATED)

    # --- data ---------------------------------------------------------------

    @action(detail=True, methods=["get"], permission_classes=[permissions.AllowAny])
    def standings(self, request, pk=None):
        contest = self.get_object()
        if contest.status == Contest.STATUS_UPCOMING and not request.user.is_staff:
            raise PermissionDenied("Natijalar musobaqa boshlangandan keyin ko'rinadi.")
        include_virtual = request.query_params.get("virtual") in ("1", "true")
        qs = ContestStanding.objects.filter(contest=contest).select_related("participant__user__profile")
        if not include_virtual:
            qs = qs.filter(participant__is_virtual=False)
        rows = sorted(qs, key=lambda s: (s.rank, s.participant.is_virtual, s.penalty, s.participant.user.username.lower()))
        labels = list(contest.contest_problems.order_by("label").values("label", "points"))
        return Response({
            "contest": {"id": contest.id, "title": contest.title, "status": contest.status},
            "problems": labels,
            "rows": [
                {
                    "rank": s.rank,
                    "user": UserBriefSerializer(s.participant.user, context={"request": request}).data,
                    "is_virtual": s.participant.is_virtual,
                    "score": s.score,
                    "penalty": s.penalty,
                    "solved": s.solved,
                    "problems": s.problem_results,
                }
                for s in rows
            ],
        })

    @action(detail=True, methods=["get"], url_path=r"problems/(?P<label>[A-Za-z0-9]+)", permission_classes=[permissions.AllowAny])
    def problem(self, request, pk=None, label=None):
        contest = self.get_object()
        if contest.status == Contest.STATUS_UPCOMING and not request.user.is_staff:
            raise PermissionDenied("Masalalar musobaqa boshlanganda ochiladi.")
        cp = contest.contest_problems.filter(label=label.upper()).select_related("problem").first()
        if cp is None:
            raise NotFound("Masala topilmadi.")
        problem = annotate_problems(type(cp.problem).objects.filter(pk=cp.problem_id), request.user).select_related("author").prefetch_related("tags").get()
        data = ProblemDetailSerializer(problem, context={"request": request}).data
        data.update({"label": cp.label, "points": cp.points, "contest_id": contest.id})
        return Response(data)

    @action(detail=True, methods=["post"], url_path="apply-ratings", permission_classes=[permissions.IsAdminUser])
    def apply_ratings(self, request, pk=None):
        contest = get_object_or_404(Contest, pk=pk)
        try:
            count = apply_contest_ratings(contest)
        except RatingError as exc:
            raise ValidationError({"non_field_errors": str(exc)})
        return Response({"detail": f"{count} ta ishtirokchining reytingi yangilandi."})
