from datetime import timedelta

from django.utils import timezone

from contests.models import Contest, ContestParticipant, ContestStanding
from contests.scoring import problem_score, recompute_standings
from core.testutils import APITest, join, make_contest, make_problem, make_user
from notifications.models import Notification
from submissions.models import Submission, Verdict

SRC = "print(1)"


class ScoringFormulaTests(APITest):
    def test_problem_score(self):
        self.assertEqual(problem_score(500, 0, 0), 500)
        self.assertEqual(problem_score(500, 10, 0), 480)       # 500 - 500*10/250
        self.assertEqual(problem_score(1000, 25, 1), 850)      # 1000 - 100 - 50
        self.assertEqual(problem_score(500, 400, 3), 150)      # floor at 30%


class StandingsTests(APITest):
    def setUp(self):
        self.a = make_problem("AL001", public=False)
        self.b = make_problem("AL002", public=False)
        self.contest = make_contest([(self.a, 500), (self.b, 1000)], start_offset=-timedelta(minutes=60))
        self.alice, self.bob, self.carl = make_user("alice"), make_user("bob"), make_user("carl")
        self.pa, self.pb, self.pc = join(self.contest, self.alice), join(self.contest, self.bob), join(self.contest, self.carl)

    def add(self, part, problem, minute, verdict):
        sub = Submission.objects.create(user=part.user, problem=problem, contest=self.contest, participant=part,
                                        language="python", source_code=SRC, verdict=verdict)
        Submission.objects.filter(pk=sub.pk).update(created_at=self.contest.start_time + timedelta(minutes=minute, seconds=5))
        return sub

    def standing(self, part):
        return ContestStanding.objects.get(participant=part)

    def test_scores_penalties_and_ranks(self):
        self.add(self.pa, self.a, 10, Verdict.WA)
        self.add(self.pa, self.a, 12, Verdict.AC)          # 500 - 24 - 50 = 426
        self.add(self.pa, self.a, 20, Verdict.AC)          # ignored (already solved)
        self.add(self.pb, self.a, 5, Verdict.CE)           # CE not penalised
        self.add(self.pb, self.a, 6, Verdict.AC)           # 500 - 12 = 488
        self.add(self.pb, self.b, 30, Verdict.TLE)
        self.add(self.pc, self.b, 25, Verdict.AC)          # 1000 - 100 = 900
        self.add(self.pc, self.a, 40, Verdict.PENDING)
        recompute_standings(self.contest)

        a, b, c = self.standing(self.pa), self.standing(self.pb), self.standing(self.pc)
        self.assertEqual((a.score, a.penalty, a.solved), (426, 12, 1))
        self.assertEqual((b.score, b.solved), (488, 1))
        self.assertEqual(b.problem_results["B"]["attempts"], 1)
        self.assertEqual(c.score, 900)
        self.assertEqual(c.problem_results["A"]["pending"], 1)
        self.assertEqual([c.rank, b.rank, a.rank], [1, 2, 3])

    def test_submissions_outside_window_are_ignored(self):
        self.add(self.pa, self.a, -5, Verdict.AC)   # before start
        self.add(self.pa, self.a, 200, Verdict.AC)  # after end
        recompute_standings(self.contest)
        self.assertEqual(self.standing(self.pa).score, 0)

    def test_ties_share_rank(self):
        self.add(self.pa, self.a, 10, Verdict.AC)
        self.add(self.pb, self.a, 10, Verdict.AC)
        recompute_standings(self.contest)
        self.assertEqual(self.standing(self.pa).rank, self.standing(self.pb).rank)

    def test_standings_endpoint(self):
        self.add(self.pa, self.a, 3, Verdict.AC)
        recompute_standings(self.contest)
        res = self.client.get(f"/api/contests/{self.contest.id}/standings/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["rows"][0]["user"]["username"], "alice")
        self.assertEqual([p["label"] for p in res.data["problems"]], ["A", "B"])

    def test_judge_result_updates_standings(self):
        sub = Submission.objects.create(user=self.alice, problem=self.a, contest=self.contest, participant=self.pa,
                                        language="python", source_code=SRC)
        self.judge(sub.id, "AC")
        self.assertGreater(self.standing(self.pa).score, 0)


class ContestAPITests(APITest):
    def setUp(self):
        self.user = make_user("alice")
        self.staff = make_user("root", staff=True)
        self.hidden = make_problem("AL001", public=False)
        self.public = make_problem("AL002")

    def test_create_requires_staff(self):
        payload = {"title": "Yangi raund", "start_time": (timezone.now() + timedelta(days=1)).isoformat(),
                   "end_time": (timezone.now() + timedelta(days=1, hours=2)).isoformat(),
                   "problems": [{"problem": "AL001", "label": "A", "points": 500}]}
        self.assertEqual(self.auth(self.user).post("/api/contests/", payload, format="json").status_code, 403)
        res = self.auth(self.staff).post("/api/contests/", payload, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        contest = Contest.objects.get(pk=res.data["id"])
        self.assertEqual(contest.contest_problems.count(), 1)
        self.assertEqual(contest.created_by, self.staff)

    def test_create_validation(self):
        start = timezone.now() + timedelta(days=1)
        client = self.auth(self.staff)
        bad_time = client.post("/api/contests/", {"title": "x", "start_time": start.isoformat(), "end_time": (start - timedelta(hours=1)).isoformat()}, format="json")
        self.assertEqual(bad_time.status_code, 400)
        dup = client.post("/api/contests/", {"title": "x", "start_time": start.isoformat(), "end_time": (start + timedelta(hours=1)).isoformat(),
                                             "problems": [{"problem": "AL001", "label": "A"}, {"problem": "AL001", "label": "B"}]}, format="json")
        self.assertEqual(dup.status_code, 400)
        missing = client.post("/api/contests/", {"title": "x", "start_time": start.isoformat(), "end_time": (start + timedelta(hours=1)).isoformat(),
                                                 "problems": [{"problem": "AL404", "label": "A"}]}, format="json")
        self.assertEqual(missing.status_code, 400)

    def test_edit_contest(self):
        contest = make_contest([(self.hidden, 500)], start_offset=timedelta(days=1))
        res = self.auth(self.staff).patch(f"/api/contests/{contest.id}/", {"title": "Yangilangan", "problems": [
            {"problem": "AL001", "label": "A", "points": 750}, {"problem": "AL002", "label": "B", "points": 1000}]}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["title"], "Yangilangan")
        self.assertEqual(len(res.data["problems"]), 2)

    def test_upcoming_contest_hides_problems(self):
        contest = make_contest([(self.hidden, 500)], start_offset=timedelta(hours=1))
        res = self.client.get(f"/api/contests/{contest.id}/")
        self.assertIsNone(res.data["problems"])
        self.assertEqual(self.client.get(f"/api/contests/{contest.id}/problems/A/").status_code, 403)
        self.assertEqual(self.client.get(f"/api/contests/{contest.id}/standings/").status_code, 403)

    def test_register_and_submit_flow(self):
        contest = make_contest([(self.hidden, 500)])
        client = self.auth(self.user)
        payload = {"problem": "AL001", "language": "python", "source_code": SRC, "contest": contest.id}
        res = client.post("/api/submissions/", payload, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("ro'yxatdan", res.data["detail"])
        self.assertEqual(client.post(f"/api/contests/{contest.id}/join/").status_code, 201)
        self.assertEqual(client.post(f"/api/contests/{contest.id}/join/").status_code, 400)
        self.assertTrue(Notification.objects.filter(user=self.user, kind="contest").exists())
        res = client.post("/api/submissions/", payload, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        sub = Submission.objects.get(pk=res.data["id"])
        self.assertEqual(sub.contest, contest)
        self.assertIsNotNone(sub.participant)
        detail = client.get(f"/api/contests/{contest.id}/problems/a/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["label"], "A")

    def test_submission_rejected_after_end_and_before_start(self):
        finished = make_contest([(self.hidden, 500)], start_offset=-timedelta(hours=3))
        join(finished, self.user)
        res = self.auth(self.user).post("/api/submissions/", {"problem": "AL001", "language": "python", "source_code": SRC, "contest": finished.id}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("tugagan", res.data["detail"])
        upcoming = make_contest([(self.public, 500)], start_offset=timedelta(hours=1), title="Keyin")
        join(upcoming, self.user)
        res = self.auth(self.user).post("/api/submissions/", {"problem": "AL002", "language": "python", "source_code": SRC, "contest": upcoming.id}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_contest_problem_becomes_public_after_end(self):
        make_contest([(self.hidden, 500)], start_offset=-timedelta(hours=3))
        res = self.auth(self.user).post("/api/submissions/", {"problem": "AL001", "language": "python", "source_code": SRC}, format="json")
        self.assertEqual(res.status_code, 201)

    def test_leave_only_before_start(self):
        upcoming = make_contest([(self.public, 500)], start_offset=timedelta(hours=1))
        client = self.auth(self.user)
        client.post(f"/api/contests/{upcoming.id}/join/")
        self.assertEqual(client.post(f"/api/contests/{upcoming.id}/leave/").status_code, 200)
        running = make_contest([(self.public, 500)], title="R")
        client.post(f"/api/contests/{running.id}/join/")
        self.assertEqual(client.post(f"/api/contests/{running.id}/leave/").status_code, 400)

    def test_virtual_participation(self):
        finished = make_contest([(self.hidden, 500)], start_offset=-timedelta(hours=3))
        client = self.auth(self.user)
        self.assertEqual(client.post(f"/api/contests/{finished.id}/join/").status_code, 400)
        self.assertEqual(client.post(f"/api/contests/{finished.id}/virtual/").status_code, 201)
        part = ContestParticipant.objects.get(contest=finished, user=self.user)
        self.assertTrue(part.is_virtual)
        res = client.post("/api/submissions/", {"problem": "AL001", "language": "python", "source_code": SRC, "contest": finished.id}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Submission.objects.get(pk=res.data["id"]).participant, part)
        self.assertEqual(client.post(f"/api/contests/{finished.id}/virtual/").status_code, 400)
        running = make_contest([(self.public, 500)], title="R")
        self.assertEqual(client.post(f"/api/contests/{running.id}/virtual/").status_code, 400)

    def test_list_filters_by_status(self):
        make_contest([(self.public, 500)], title="Running")
        make_contest([(self.public, 500)], start_offset=timedelta(days=1), title="Upcoming")
        make_contest([(self.public, 500)], start_offset=-timedelta(days=3), title="Past")
        titles = lambda s: [c["title"] for c in self.client.get(f"/api/contests/?status={s}").data["results"]]  # noqa: E731
        self.assertEqual(titles("running"), ["Running"])
        self.assertEqual(titles("upcoming"), ["Upcoming"])
        self.assertEqual(titles("finished"), ["Past"])

    def test_private_contest_hidden(self):
        make_contest([(self.public, 500)], title="Secret", is_public=False)
        self.assertEqual(self.client.get("/api/contests/").data["count"], 0)
        self.assertEqual(self.auth(self.staff).get("/api/contests/").data["count"], 1)
