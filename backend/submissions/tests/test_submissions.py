from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core.testutils import JUDGE_TOKEN, APITest, join, make_contest, make_problem, make_user
from submissions.models import CustomRun, Submission, SubmissionResult, Verdict

SRC = "print(sum(map(int, input().split())))"


class SubmissionCreateTests(APITest):
    def setUp(self):
        self.user = make_user("alice")
        self.problem = make_problem("AL001")

    def submit(self, user=None, **data):
        payload = {"problem": "AL001", "language": "python", "source_code": SRC, **data}
        return self.auth(user or self.user).post("/api/submissions/", payload, format="json")

    def test_requires_authentication(self):
        res = self.client.post("/api/submissions/", {"problem": "AL001", "language": "python", "source_code": SRC}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_creates_pending_submission_and_enqueues(self):
        with mock.patch("submissions.views.enqueue") as enqueue, self.captureOnCommitCallbacks(execute=True):
            res = self.submit()
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["verdict"], "PENDING")
        enqueue.assert_called_once_with("submission", res.data["id"])

    def test_validation(self):
        self.assertEqual(self.submit(source_code="   ").status_code, 400)
        self.assertEqual(self.submit(language="java").status_code, 400)
        self.assertEqual(self.submit(problem="AL999").status_code, 400)
        self.assertEqual(self.submit(source_code="x" * (64 * 1024 + 1)).status_code, 400)

    def test_cannot_submit_to_hidden_problem_without_contest(self):
        make_problem("AL002", public=False)
        self.assertEqual(self.submit(problem="AL002").status_code, 400)

    def test_problem_without_tests_rejected(self):
        make_problem("AL003", tests=())
        res = self.submit(problem="AL003")
        self.assertEqual(res.status_code, 400)
        self.assertIn("testlar", res.data["detail"])

    def test_submission_rate_limit(self):
        from django.core.cache import cache
        from rest_framework.throttling import ScopedRateThrottle

        cache.clear()
        with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"submit": "2/min"}):
            codes = [self.submit().status_code for _ in range(3)]
        self.assertEqual(codes, [201, 201, 429])


class JudgeAPITests(APITest):
    def setUp(self):
        self.user = make_user("alice")
        self.problem = make_problem("AL001")
        self.sub = Submission.objects.create(user=self.user, problem=self.problem, language="python", source_code=SRC)

    def test_internal_api_requires_token(self):
        for client in (APIClient(), self.auth(make_user("admin", staff=True))):
            res = client.post("/api/internal/judge/claim/", {}, format="json")
            self.assertEqual(res.status_code, 403)
        bad = APIClient()
        bad.credentials(HTTP_X_JUDGE_TOKEN="wrong")
        self.assertEqual(bad.post("/api/internal/judge/claim/", {}, format="json").status_code, 403)

    @override_settings(JUDGE_API_TOKEN="")
    def test_internal_api_disabled_without_configured_token(self):
        client = APIClient()
        client.credentials(HTTP_X_JUDGE_TOKEN="")
        self.assertEqual(client.post("/api/internal/judge/claim/", {}, format="json").status_code, 403)

    def test_claim_is_atomic_and_contains_tests(self):
        judge = self.judge_client()
        job = judge.post("/api/internal/judge/claim/", {"kind": "submission", "id": self.sub.id}, format="json")
        self.assertEqual(job.status_code, 200)
        self.assertEqual(len(job.data["tests"]), 2)
        self.assertEqual(job.data["tests"][1]["input"], "5 5\n")  # hidden tests only go to the judge
        again = judge.post("/api/internal/judge/claim/", {"kind": "submission", "id": self.sub.id}, format="json")
        self.assertEqual(again.status_code, 204)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.verdict, Verdict.RUNNING)

    def test_claim_any_picks_oldest_pending_and_recovers_stale(self):
        judge = self.judge_client()
        self.assertEqual(judge.post("/api/internal/judge/claim/", {}, format="json").data["id"], self.sub.id)
        self.assertEqual(judge.post("/api/internal/judge/claim/", {}, format="json").status_code, 204)
        Submission.objects.filter(pk=self.sub.pk).update(judging_started_at=timezone.now() - timedelta(hours=1))
        self.assertEqual(judge.post("/api/internal/judge/claim/", {}, format="json").data["id"], self.sub.id)

    def test_result_stored(self):
        tests = list(self.problem.test_cases.order_by("order"))
        self.judge(self.sub.id, "WA", failed_test=2, results=[
            {"test_id": tests[0].id, "test_number": 1, "verdict": "AC", "time_ms": 5, "memory_kb": 900},
            {"test_id": tests[1].id, "test_number": 2, "verdict": "WA", "time_ms": 7, "memory_kb": 950},
        ])
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.verdict, Verdict.WA)
        self.assertEqual(self.sub.failed_test, 2)
        self.assertEqual(self.sub.tests_passed, 1)
        self.assertEqual(self.sub.tests_total, 2)
        self.assertEqual(SubmissionResult.objects.filter(submission=self.sub).count(), 2)

    def test_result_rejected_when_not_running_or_invalid(self):
        judge = self.judge_client()
        res = judge.post("/api/internal/judge/result/", {"kind": "submission", "id": self.sub.id, "verdict": "AC"}, format="json")
        self.assertEqual(res.status_code, 409)
        judge.post("/api/internal/judge/claim/", {"kind": "submission", "id": self.sub.id}, format="json")
        res = judge.post("/api/internal/judge/result/", {"kind": "submission", "id": self.sub.id, "verdict": "PENDING"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_requeue(self):
        judge = self.judge_client()
        judge.post("/api/internal/judge/claim/", {"kind": "submission", "id": self.sub.id}, format="json")
        judge.post("/api/internal/judge/requeue/", {"kind": "submission", "id": self.sub.id}, format="json")
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.verdict, Verdict.PENDING)


class SubmissionVisibilityTests(APITest):
    def setUp(self):
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        self.problem = make_problem("AL001")
        self.sub = Submission.objects.create(user=self.alice, problem=self.problem, language="python", source_code=SRC, verdict=Verdict.AC)

    def test_detail_never_exposes_test_data(self):
        res = self.auth(self.alice).get(f"/api/submissions/{self.sub.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("5 5", res.content.decode())

    def test_source_visible_to_owner_and_staff_and_solvers_only(self):
        self.assertEqual(self.auth(self.alice).get(f"/api/submissions/{self.sub.id}/").data["source_code"], SRC)
        self.assertIsNone(self.auth(self.bob).get(f"/api/submissions/{self.sub.id}/").data["source_code"])
        self.assertIsNone(self.client.get(f"/api/submissions/{self.sub.id}/").data["source_code"])
        Submission.objects.create(user=self.bob, problem=self.problem, language="python", source_code="b", verdict=Verdict.AC)
        self.assertEqual(self.auth(self.bob).get(f"/api/submissions/{self.sub.id}/").data["source_code"], SRC)
        self.assertEqual(self.auth(make_user("root", staff=True)).get(f"/api/submissions/{self.sub.id}/").data["source_code"], SRC)

    def test_private_profile_hides_submissions(self):
        self.alice.profile.show_submissions_publicly = False
        self.alice.profile.save()
        self.assertEqual(self.auth(self.bob).get(f"/api/submissions/{self.sub.id}/").status_code, 404)
        self.assertEqual(self.auth(self.alice).get(f"/api/submissions/{self.sub.id}/").status_code, 200)

    def test_running_contest_submissions_hidden_from_others(self):
        hidden = make_problem("AL002", public=False)
        contest = make_contest([(hidden, 500)])
        part = join(contest, self.alice)
        sub = Submission.objects.create(user=self.alice, problem=hidden, contest=contest, participant=part, language="python", source_code=SRC)
        self.assertEqual(self.auth(self.bob).get(f"/api/submissions/{sub.id}/").status_code, 404)
        ids = [s["id"] for s in self.auth(self.bob).get("/api/submissions/").data["results"]]
        self.assertNotIn(sub.id, ids)
        self.assertEqual(self.auth(self.alice).get(f"/api/submissions/{sub.id}/").status_code, 200)
        contest.end_time = timezone.now() - timedelta(minutes=1)
        contest.start_time = contest.end_time - timedelta(hours=2)
        contest.save()
        part.start_time = contest.start_time
        part.save()
        self.assertEqual(self.auth(self.bob).get(f"/api/submissions/{sub.id}/").status_code, 200)

    def test_list_filters(self):
        Submission.objects.create(user=self.bob, problem=self.problem, language="cpp", source_code="x", verdict=Verdict.WA)
        def ids(q):
            return len(self.client.get(f"/api/submissions/?{q}").data["results"])
        self.assertEqual(ids("user=bob"), 1)
        self.assertEqual(ids("language=cpp"), 1)
        self.assertEqual(ids("verdict=AC"), 1)
        self.assertEqual(ids("problem=al001"), 2)
        self.assertEqual(len(self.auth(self.alice).get("/api/submissions/?mine=1").data["results"]), 1)


class CustomRunTests(APITest):
    def setUp(self):
        self.user = make_user("alice")

    def test_run_lifecycle(self):
        with mock.patch("submissions.views.enqueue") as enqueue, self.captureOnCommitCallbacks(execute=True):
            res = self.auth(self.user).post("/api/runs/", {"language": "python", "source_code": "print(input())", "input_data": "salom"}, format="json")
        self.assertEqual(res.status_code, 201)
        enqueue.assert_called_once_with("run", res.data["id"])
        judge = self.judge_client()
        job = judge.post("/api/internal/judge/claim/", {"kind": "run", "id": res.data["id"]}, format="json").data
        self.assertEqual(job["input"], "salom")
        judge.post("/api/internal/judge/result/", {"kind": "run", "id": job["id"], "status": "OK", "stdout": "salom\n", "stderr": "", "exit_code": 0, "time_ms": 12, "memory_kb": 9000}, format="json")
        run = self.auth(self.user).get(f"/api/runs/{res.data['id']}/").data
        self.assertEqual(run["status"], "OK")
        self.assertEqual(run["stdout"], "salom\n")

    def test_runs_do_not_create_submissions(self):
        self.auth(self.user).post("/api/runs/", {"language": "python", "source_code": "print(1)"}, format="json")
        self.assertEqual(Submission.objects.count(), 0)
        self.assertEqual(CustomRun.objects.count(), 1)

    def test_runs_are_private(self):
        run = CustomRun.objects.create(user=self.user, language="python", source_code="print(1)")
        self.assertEqual(self.auth(make_user("bob")).get(f"/api/runs/{run.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/runs/{run.id}/").status_code, 401)

    def test_input_size_limit(self):
        res = self.auth(self.user).post("/api/runs/", {"language": "python", "source_code": "print(1)", "input_data": "x" * (1024 * 1024 + 1)}, format="json")
        self.assertEqual(res.status_code, 400)


class QueueTests(APITest):
    @override_settings(REDIS_URL="redis://localhost:6399/0")
    def test_enqueue_pushes_json_reference(self):
        from submissions import queue

        fake = mock.Mock()
        with mock.patch.object(queue, "_redis", return_value=fake):
            self.assertTrue(queue.enqueue("submission", 5))
        key, payload = fake.rpush.call_args[0]
        self.assertEqual(key, "algolab:queue:submissions")
        self.assertEqual(payload, '{"kind": "submission", "id": 5}')

    def test_enqueue_failure_is_not_fatal(self):
        from submissions import queue

        fake = mock.Mock()
        fake.rpush.side_effect = ConnectionError("down")
        with mock.patch.object(queue, "_redis", return_value=fake):
            self.assertFalse(queue.enqueue("run", 1))


class JudgeTokenHeaderTests(APITest):
    def test_token_header_name(self):
        client = APIClient()
        client.credentials(HTTP_X_JUDGE_TOKEN=JUDGE_TOKEN)
        self.assertEqual(client.post("/api/internal/judge/claim/", {}, format="json").status_code, 204)
