from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from contests.models import ContestProblem

from .models import CustomRun, Language, Submission, Verdict
from .queue import enqueue
from .serializers import (
    CustomRunCreateSerializer,
    CustomRunSerializer,
    SubmissionCreateSerializer,
    SubmissionDetailSerializer,
    SubmissionListSerializer,
)
from .visibility import visible_submissions


def contest_labels_for(submissions):
    contest_ids = {s.contest_id for s in submissions if s.contest_id}
    if not contest_ids:
        return {}
    return {
        (cp.contest_id, cp.problem_id): cp.label
        for cp in ContestProblem.objects.filter(contest_id__in=contest_ids).only("contest_id", "problem_id", "label")
    }


class SubmissionListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    throttle_scope = "submit"

    def get_throttles(self):
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    def get_serializer_class(self):
        return SubmissionCreateSerializer if self.request.method == "POST" else SubmissionListSerializer

    def get_queryset(self):
        params = self.request.query_params
        qs = Submission.objects.select_related("user__profile", "problem")
        if params.get("mine") in ("1", "true") and self.request.user.is_authenticated:
            qs = qs.filter(user=self.request.user)
        if params.get("user"):
            qs = qs.filter(user__username__iexact=params["user"])
        if params.get("problem"):
            qs = qs.filter(problem__code__iexact=params["problem"])
        if params.get("language") in Language.values:
            qs = qs.filter(language=params["language"])
        if params.get("verdict") in Verdict.values:
            qs = qs.filter(verdict=params["verdict"])
        if params.get("contest"):
            try:
                qs = qs.filter(contest_id=int(params["contest"]))
            except ValueError:
                return Submission.objects.none()
        return visible_submissions(qs, self.request.user).order_by("-id")

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        context = {**self.get_serializer_context(), "contest_labels": contest_labels_for(page)}
        return self.get_paginated_response(SubmissionListSerializer(page, many=True, context=context).data)

    def create(self, request, *args, **kwargs):
        serializer = SubmissionCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            submission = serializer.save()
            transaction.on_commit(lambda: enqueue("submission", submission.pk))
        if submission.contest_id:
            from contests.scoring import recompute_standings

            recompute_standings(submission.contest)
        data = SubmissionDetailSerializer(submission, context={"request": request}).data
        return Response(data, status=status.HTTP_201_CREATED)


class SubmissionDetailView(generics.RetrieveAPIView):
    serializer_class = SubmissionDetailSerializer
    permission_classes = [permissions.AllowAny]

    def get_object(self):
        qs = visible_submissions(Submission.objects.select_related("user__profile", "problem"), self.request.user)
        return get_object_or_404(qs.prefetch_related("results"), pk=self.kwargs["pk"])

    def retrieve(self, request, *args, **kwargs):
        obj = self.get_object()
        context = {**self.get_serializer_context(), "contest_labels": contest_labels_for([obj])}
        return Response(SubmissionDetailSerializer(obj, context=context).data)


class CustomRunCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "run"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        serializer = CustomRunCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            run = serializer.save()
            transaction.on_commit(lambda: enqueue("run", run.pk))
        return Response(CustomRunSerializer(run).data, status=status.HTTP_201_CREATED)


class CustomRunDetailView(generics.RetrieveAPIView):
    serializer_class = CustomRunSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CustomRun.objects.filter(user=self.request.user)
