"""Shared fixtures for the backend test-suite."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from contests.models import Contest, ContestParticipant, ContestProblem
from problems.models import Problem, ProblemTag, Tag
from problems.models import TestCase as JudgeTest

User = get_user_model()
PASSWORD = "Test-Password-42"
JUDGE_TOKEN = "test-judge-token"


def make_user(username="alice", staff=False, **extra):
    return User.objects.create_user(username=username, email=f"{username}@example.com", password=PASSWORD,
                                    is_staff=staff, **extra)


def make_problem(code="AL001", public=True, tests=(("1 2\n", "3\n", True), ("5 5\n", "10\n", False)), **extra):
    problem = Problem.objects.create(
        code=code, title=extra.pop("title", f"Masala {code}"), statement="Shart", input_spec="Kirish",
        output_spec="Chiqish", is_public=public, **extra,
    )
    for i, (inp, out, sample) in enumerate(tests, start=1):
        JudgeTest.objects.create(problem=problem, order=i, input_data=inp, output_data=out, is_sample=sample)
    return problem


def tag(problem, name):
    t, _ = Tag.objects.get_or_create(name=name)
    ProblemTag.objects.create(problem=problem, tag=t)
    return t


def make_contest(problems, start_offset=-timedelta(minutes=30), duration=timedelta(hours=2), **extra):
    start = timezone.now() + start_offset
    contest = Contest.objects.create(title=extra.pop("title", "Test raund"), start_time=start, end_time=start + duration, **extra)
    for i, (p, pts) in enumerate(problems):
        ContestProblem.objects.create(contest=contest, problem=p, label="ABCDEFGH"[i], points=pts)
    return contest


def join(contest, user, virtual=False, start=None):
    return ContestParticipant.objects.create(contest=contest, user=user, is_virtual=virtual,
                                             start_time=start or contest.start_time)


@override_settings(JUDGE_API_TOKEN=JUDGE_TOKEN, REDIS_URL="")
class APITest(APITestCase):
    def _pre_setup(self):
        super()._pre_setup()
        cache.clear()  # throttle counters and cached stats must not leak between tests

    def auth(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def judge_client(self):
        client = APIClient()
        client.credentials(HTTP_X_JUDGE_TOKEN=JUDGE_TOKEN)
        return client

    def judge(self, submission_id, verdict, results=None, **extra):
        """Simulate the judge worker: claim the submission and post a result."""
        judge = self.judge_client()
        claim = judge.post("/api/internal/judge/claim/", {"kind": "submission", "id": submission_id}, format="json")
        self.assertEqual(claim.status_code, 200, claim.content)
        payload = {"kind": "submission", "id": submission_id, "verdict": verdict, "time_ms": 10, "memory_kb": 1000,
                   "results": results or [], **extra}
        res = judge.post("/api/internal/judge/result/", payload, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        return claim.json()
