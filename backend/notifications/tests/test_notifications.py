from django.core.management import call_command

from core.testutils import APITest, make_user
from notifications.models import Announcement, Notification
from problems.models import Problem
from submissions.models import Submission


class NotificationTests(APITest):
    def setUp(self):
        self.user = make_user("alice")
        self.other = make_user("bob")
        self.n1 = Notification.objects.create(user=self.user, title="Salom")
        Notification.objects.create(user=self.other, title="Boshqa")

    def test_list_only_own(self):
        res = self.auth(self.user).get("/api/notifications/")
        self.assertEqual([n["title"] for n in res.data["results"]], ["Salom"])
        self.assertEqual(self.client.get("/api/notifications/").status_code, 401)

    def test_mark_read(self):
        client = self.auth(self.user)
        self.assertEqual(client.get("/api/notifications/unread-count/").data["unread"], 1)
        self.assertEqual(self.auth(self.other).post(f"/api/notifications/{self.n1.id}/read/").status_code, 404)
        client.post(f"/api/notifications/{self.n1.id}/read/")
        self.assertEqual(client.get("/api/notifications/unread-count/").data["unread"], 0)

    def test_mark_all(self):
        Notification.objects.create(user=self.user, title="Ikkinchi")
        self.auth(self.user).post("/api/notifications/read-all/")
        self.assertFalse(Notification.objects.filter(user=self.user, is_read=False).exists())

    def test_announcements_public(self):
        Announcement.objects.create(title="E'lon", body="Matn")
        Announcement.objects.create(title="Qoralama", body="x", is_published=False)
        res = self.client.get("/api/announcements/")
        self.assertEqual([a["title"] for a in res.data["results"]], ["E'lon"])


class HomeAndHealthTests(APITest):
    def test_health(self):
        res = self.client.get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["database"], "ok")

    def test_seed_and_home_stats(self):
        call_command("seed_demo", demo_password="Seed-pass-2026", stdout=open("nul" if __import__("os").name == "nt" else "/dev/null", "w"))
        self.assertGreaterEqual(Problem.objects.visible().count(), 15)
        self.assertGreater(Submission.objects.count(), 20)
        self.assertTrue(all(s.verdict == "PENDING" for s in Submission.objects.all()))  # verdicts come from the judge only
        from django.core.cache import cache

        cache.clear()
        res = self.client.get("/api/stats/home/")
        self.assertEqual(res.status_code, 200)
        self.assertGreaterEqual(res.data["stats"]["problems"], 15)
        self.assertTrue(res.data["recent_problems"])
        self.assertTrue(res.data["upcoming_contests"])
        self.assertTrue(res.data["popular_tags"])
        # seeding twice is safe
        call_command("seed_demo", demo_password="Seed-pass-2026", stdout=open("nul" if __import__("os").name == "nt" else "/dev/null", "w"))
        self.assertEqual(Problem.objects.count(), 18)
