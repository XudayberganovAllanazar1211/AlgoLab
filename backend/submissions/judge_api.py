"""Internal API used exclusively by the trusted judge worker.

It is protected by a shared secret (``JUDGE_API_TOKEN``) sent in the
``X-Judge-Token`` header and is disabled when no token is configured. In the
Docker deployment Nginx additionally refuses ``/api/internal/`` from the
outside, so only containers on the internal network can reach it.

This is the only place where hidden test data leaves the database.
"""
import hmac
import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FINAL_VERDICTS, CustomRun, RunStatus, Submission, SubmissionResult, Verdict

logger = logging.getLogger(__name__)

STDOUT_LIMIT = 64 * 1024
STDERR_LIMIT = 16 * 1024
COMPILE_LIMIT = 16 * 1024


class HasJudgeToken(BasePermission):
    def has_permission(self, request, view):
        expected = settings.JUDGE_API_TOKEN
        provided = request.headers.get("X-Judge-Token", "")
        return bool(expected) and hmac.compare_digest(expected.encode(), provided.encode())


class JudgeAPIView(APIView):
    authentication_classes = []
    permission_classes = [HasJudgeToken]
    throttle_classes = []


def _truncate(text, limit):
    text = text or ""
    if len(text) > limit:
        return text[:limit] + "\n... (qisqartirildi)"
    return text


def _submission_job(sub):
    problem = sub.problem
    tests = [
        {"id": t.id, "input": t.input_data, "output": t.output_data}
        for t in problem.test_cases.order_by("order", "id")
    ]
    return {
        "kind": "submission",
        "id": sub.id,
        "language": sub.language,
        "source_code": sub.source_code,
        "time_limit_ms": problem.time_limit_ms,
        "memory_limit_mb": problem.memory_limit_mb,
        "checker": problem.checker,
        "tests": tests,
    }


def _run_job(run):
    return {
        "kind": "run",
        "id": run.id,
        "language": run.language,
        "source_code": run.source_code,
        "input": run.input_data,
        "time_limit_ms": run.time_limit_ms,
        "memory_limit_mb": run.memory_limit_mb,
    }


def _try_claim(model, status_field, pending, running, pk):
    now = timezone.now()
    stale_before = now - timedelta(seconds=settings.JUDGE_STALE_SECONDS)
    qs = model.objects.filter(pk=pk)
    claimed = qs.filter(**{status_field: pending}).update(**{status_field: running, "judging_started_at": now})
    if not claimed:
        claimed = qs.filter(**{status_field: running, "judging_started_at__lt": stale_before}).update(judging_started_at=now)
    return bool(claimed)


def _claim_specific(kind, pk):
    if kind == "run":
        if _try_claim(CustomRun, "status", RunStatus.PENDING, RunStatus.RUNNING, pk):
            return _run_job(CustomRun.objects.get(pk=pk))
    elif _try_claim(Submission, "verdict", Verdict.PENDING, Verdict.RUNNING, pk):
        return _submission_job(Submission.objects.select_related("problem").get(pk=pk))
    return None


def _claim_any():
    stale_before = timezone.now() - timedelta(seconds=settings.JUDGE_STALE_SECONDS)
    candidates = [
        ("run", CustomRun.objects.filter(status=RunStatus.PENDING)),
        ("submission", Submission.objects.filter(verdict=Verdict.PENDING)),
        ("run", CustomRun.objects.filter(status=RunStatus.RUNNING, judging_started_at__lt=stale_before)),
        ("submission", Submission.objects.filter(verdict=Verdict.RUNNING, judging_started_at__lt=stale_before)),
    ]
    for kind, qs in candidates:
        for pk in qs.order_by("id").values_list("id", flat=True)[:5]:
            job = _claim_specific(kind, pk)
            if job:
                return job
    return None


class ClaimView(JudgeAPIView):
    def post(self, request):
        kind = request.data.get("kind")
        pk = request.data.get("id")
        if pk is not None:
            if kind not in ("submission", "run"):
                return Response({"detail": "invalid kind"}, status=status.HTTP_400_BAD_REQUEST)
            job = _claim_specific(kind, int(pk))
        else:
            job = _claim_any()
        if job is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response(job)


def _uint(value, default=0):
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


class ResultView(JudgeAPIView):
    def post(self, request):
        data = request.data
        kind = data.get("kind")
        try:
            pk = int(data.get("id"))
        except (TypeError, ValueError):
            return Response({"detail": "invalid id"}, status=status.HTTP_400_BAD_REQUEST)
        if kind == "run":
            return self._save_run(pk, data)
        if kind == "submission":
            return self._save_submission(pk, data)
        return Response({"detail": "invalid kind"}, status=status.HTTP_400_BAD_REQUEST)

    def _save_run(self, pk, data):
        run_status = data.get("status")
        if run_status not in RunStatus.values or run_status in (RunStatus.PENDING, RunStatus.RUNNING):
            return Response({"detail": "invalid status"}, status=status.HTTP_400_BAD_REQUEST)
        updated = CustomRun.objects.filter(pk=pk, status=RunStatus.RUNNING).update(
            status=run_status,
            stdout=_truncate(data.get("stdout"), STDOUT_LIMIT),
            stderr=_truncate(data.get("stderr"), STDERR_LIMIT),
            compile_output=_truncate(data.get("compile_output"), COMPILE_LIMIT),
            exit_code=data.get("exit_code") if isinstance(data.get("exit_code"), int) else None,
            time_ms=_uint(data.get("time_ms")),
            memory_kb=_uint(data.get("memory_kb")),
            finished_at=timezone.now(),
        )
        if not updated:
            return Response({"detail": "not running"}, status=status.HTTP_409_CONFLICT)
        return Response({"ok": True})

    def _save_submission(self, pk, data):
        verdict = data.get("verdict")
        if verdict not in FINAL_VERDICTS:
            return Response({"detail": "invalid verdict"}, status=status.HTTP_400_BAD_REQUEST)
        results = data.get("results") or []
        with transaction.atomic():
            sub = Submission.objects.select_for_update().filter(pk=pk).first()
            if sub is None or sub.verdict != Verdict.RUNNING:
                return Response({"detail": "not running"}, status=status.HTTP_409_CONFLICT)
            valid_test_ids = set(sub.problem.test_cases.values_list("id", flat=True))
            sub.results.all().delete()
            rows = []
            for idx, r in enumerate(results, start=1):
                v = r.get("verdict")
                if v not in FINAL_VERDICTS:
                    continue
                test_id = r.get("test_id")
                rows.append(SubmissionResult(
                    submission=sub,
                    test_case_id=test_id if test_id in valid_test_ids else None,
                    test_number=_uint(r.get("test_number"), idx) or idx,
                    verdict=v,
                    time_ms=_uint(r.get("time_ms")),
                    memory_kb=_uint(r.get("memory_kb")),
                ))
            SubmissionResult.objects.bulk_create(rows)
            sub.verdict = verdict
            sub.time_ms = _uint(data.get("time_ms")) if verdict not in (Verdict.CE, Verdict.SE) else None
            sub.memory_kb = _uint(data.get("memory_kb")) if verdict not in (Verdict.CE, Verdict.SE) else None
            sub.failed_test = _uint(data.get("failed_test")) or None
            sub.tests_total = len(valid_test_ids)
            sub.tests_passed = sum(1 for r in rows if r.verdict == Verdict.AC)
            sub.compile_output = _truncate(data.get("compile_output"), COMPILE_LIMIT)
            sub.error_message = _truncate(data.get("error_message"), STDERR_LIMIT)
            sub.judged_at = timezone.now()
            sub.save()

        if sub.contest_id:
            from contests.scoring import recompute_standings

            try:
                recompute_standings(sub.contest)
            except Exception:  # noqa: BLE001 - standings can be rebuilt later
                logger.exception("Failed to recompute standings for contest %s", sub.contest_id)
        return Response({"ok": True})


class RequeueView(JudgeAPIView):
    """Lets the worker hand a job back (e.g. on shutdown) so it is picked up again."""

    def post(self, request):
        kind, pk = request.data.get("kind"), request.data.get("id")
        if kind == "run":
            CustomRun.objects.filter(pk=pk, status=RunStatus.RUNNING).update(status=RunStatus.PENDING, judging_started_at=None)
        elif kind == "submission":
            Submission.objects.filter(pk=pk, verdict=Verdict.RUNNING).update(verdict=Verdict.PENDING, judging_started_at=None)
        else:
            return Response({"detail": "invalid kind"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"ok": True})
