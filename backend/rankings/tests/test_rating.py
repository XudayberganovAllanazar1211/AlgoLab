from datetime import timedelta

from contests.scoring import recompute_standings
from core.testutils import APITest, join, make_contest, make_problem, make_user
from notifications.models import Notification
from rankings.models import RatingHistory
from rankings.rating import RatingError, apply_contest_ratings, calculate_deltas, win_probability
from submissions.models import Submission, Verdict


class RatingMathTests(APITest):
    def test_win_probability(self):
        self.assertAlmostEqual(win_probability(1500, 1500), 0.5)
        self.assertAlmostEqual(win_probability(1900, 1500), 1 / (1 + 10 ** -1))
        self.assertAlmostEqual(win_probability(1500, 1700) + win_probability(1700, 1500), 1.0)

    def test_equal_ratings_winner_gains_loser_loses(self):
        deltas = calculate_deltas([("a", 1500, 1), ("b", 1500, 2), ("c", 1500, 3), ("d", 1500, 4)])
        self.assertGreater(deltas["a"], 0)
        self.assertLess(deltas["d"], 0)
        self.assertGreater(deltas["a"], deltas["b"])
        self.assertGreater(deltas["b"], deltas["c"])

    def test_total_change_is_not_inflationary(self):
        players = [(i, 1200 + 50 * i, i + 1) for i in range(12)]
        deltas = calculate_deltas(players)
        self.assertLessEqual(sum(deltas.values()), 0)
        self.assertGreater(sum(deltas.values()), -5 * len(players))

    def test_expected_result_changes_little(self):
        # Ten players finish exactly in rating order: the middle of the field barely moves,
        # and every change is far smaller than if the order had been fully reversed.
        expected = calculate_deltas([(i, 2000 - 100 * i, i + 1) for i in range(10)])
        reversed_ = calculate_deltas([(i, 2000 - 100 * i, 10 - i) for i in range(10)])
        for i in range(3, 7):
            self.assertLess(abs(expected[i]), 15)
        for i in range(10):
            self.assertLess(abs(expected[i]), abs(reversed_[i]) + 1)

    def test_upset_moves_ratings_a_lot(self):
        deltas = calculate_deltas([("weak", 1200, 1), ("strong", 2200, 2)])
        self.assertGreater(deltas["weak"], 100)
        self.assertLess(deltas["strong"], -100)

    def test_single_participant_unchanged(self):
        self.assertEqual(calculate_deltas([("solo", 1500, 1)]), {"solo": 0})


class ApplyRatingsTests(APITest):
    def setUp(self):
        self.problem = make_problem("AL001")
        self.contest = make_contest([(self.problem, 500)], start_offset=-timedelta(hours=3), is_rated=True)
        self.users = [make_user(n) for n in ("u1", "u2", "u3")]
        for minute, user in zip((5, 20, None), self.users):
            part = join(self.contest, user)
            if minute is None:
                verdict, minute = Verdict.WA, 30
            else:
                verdict = Verdict.AC
            sub = Submission.objects.create(user=user, problem=self.problem, contest=self.contest, participant=part,
                                            language="python", source_code="x", verdict=verdict)
            Submission.objects.filter(pk=sub.pk).update(created_at=self.contest.start_time + timedelta(minutes=minute))
        join(self.contest, make_user("lurker"))  # registered but never submitted -> not rated
        recompute_standings(self.contest)

    def test_apply_once(self):
        self.assertEqual(apply_contest_ratings(self.contest), 3)
        ratings = {u.username: u.profile.__class__.objects.get(user=u).rating for u in self.users}
        self.assertGreater(ratings["u1"], 1400)
        self.assertLess(ratings["u3"], 1400)
        self.assertEqual(RatingHistory.objects.count(), 3)
        self.assertEqual(Notification.objects.filter(kind="rating").count(), 3)
        with self.assertRaises(RatingError):
            apply_contest_ratings(self.contest)
        self.assertEqual(RatingHistory.objects.count(), 3)

    def test_unfinished_or_unrated_contest_rejected(self):
        running = make_contest([(self.problem, 500)], title="Live")
        with self.assertRaises(RatingError):
            apply_contest_ratings(running)
        self.contest.is_rated = False
        self.contest.save()
        with self.assertRaises(RatingError):
            apply_contest_ratings(self.contest)

    def test_pending_submissions_block_rating(self):
        part = self.contest.participants.get(user=self.users[0])
        Submission.objects.create(user=self.users[0], problem=self.problem, contest=self.contest, participant=part,
                                  language="python", source_code="x", verdict=Verdict.PENDING)
        with self.assertRaises(RatingError):
            apply_contest_ratings(self.contest)

    def test_apply_ratings_endpoint_requires_admin(self):
        url = f"/api/contests/{self.contest.id}/apply-ratings/"
        self.assertEqual(self.auth(self.users[0]).post(url).status_code, 403)
        res = self.auth(make_user("root", staff=True)).post(url)
        self.assertEqual(res.status_code, 200, res.content)

    def test_leaderboard_orders_by_rating(self):
        apply_contest_ratings(self.contest)
        res = self.client.get("/api/rankings/?rated=1")
        names = [r["username"] for r in res.data["results"]]
        self.assertEqual(names, ["u1", "u2", "u3"])
        self.assertEqual(res.data["results"][0]["position"], 1)
        self.assertEqual(self.client.get("/api/rankings/").data["count"], 4)

    def test_profile_shows_rating_history(self):
        apply_contest_ratings(self.contest)
        res = self.client.get("/api/users/u1/")
        self.assertEqual(len(res.data["rating_history"]), 1)
        self.assertEqual(res.data["rated_contests"], 1)
        self.assertNotEqual(res.data["rank"], "Reytingsiz")
