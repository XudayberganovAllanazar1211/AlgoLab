import io
import zipfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase

from core.testutils import APITest, make_contest, make_problem, make_user, tag
from problems.models import Problem
from problems.sample_data import PROBLEMS, build_tests
from submissions.models import Submission, Verdict


class ProblemModelTests(TestCase):
    def test_next_code(self):
        self.assertEqual(Problem.next_code(), "AL001")
        make_problem("AL007")
        self.assertEqual(Problem.next_code(), "AL008")

    def test_code_unique(self):
        make_problem("AL001")
        with self.assertRaises(IntegrityError):
            make_problem("AL001")

    def test_visibility_rules(self):
        public = make_problem("AL001")
        hidden = make_problem("AL002", public=False)
        in_running = make_problem("AL003", public=False)
        in_finished = make_problem("AL004", public=False)
        make_contest([(in_running, 500)])
        make_contest([(in_finished, 500)], start_offset=-timedelta(days=2))
        visible = set(Problem.objects.visible().values_list("code", flat=True))
        self.assertEqual(visible, {public.code, in_finished.code})
        self.assertNotIn(hidden.code, visible)


class ProblemAPITests(APITest):
    def setUp(self):
        self.p1 = make_problem("AL001", difficulty=800, title="Yig'indi")
        self.p2 = make_problem("AL002", difficulty=1600, title="Graf")
        self.p3 = make_problem("AL003", difficulty=2200, title="Daraxt")
        self.hidden = make_problem("AL004", public=False)
        tag(self.p1, "Matematika")
        tag(self.p2, "Graflar")
        tag(self.p3, "Graflar")
        self.user = make_user("alice")

    def codes(self, res):
        return [p["code"] for p in res.data["results"]]

    def test_list_excludes_hidden(self):
        res = self.client.get("/api/problems/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.codes(res), ["AL001", "AL002", "AL003"])

    def test_filters_and_sorting(self):
        self.assertEqual(self.codes(self.client.get("/api/problems/?q=graf")), ["AL002"])
        self.assertEqual(self.codes(self.client.get("/api/problems/?level=hard")), ["AL003"])
        self.assertEqual(self.codes(self.client.get("/api/problems/?difficulty_min=1000&difficulty_max=2000")), ["AL002"])
        self.assertEqual(self.codes(self.client.get("/api/problems/?tags=graflar")), ["AL002", "AL003"])
        self.assertEqual(self.codes(self.client.get("/api/problems/?ordering=-difficulty")), ["AL003", "AL002", "AL001"])

    def test_pagination(self):
        res = self.client.get("/api/problems/?page_size=2")
        self.assertEqual(res.data["count"], 3)
        self.assertEqual(res.data["num_pages"], 2)
        self.assertEqual(len(res.data["results"]), 2)

    def test_status_filter_and_acceptance(self):
        Submission.objects.create(user=self.user, problem=self.p1, language="python", source_code="x", verdict=Verdict.AC)
        Submission.objects.create(user=self.user, problem=self.p2, language="python", source_code="x", verdict=Verdict.WA)
        client = self.auth(self.user)
        self.assertEqual(self.codes(client.get("/api/problems/?status=solved")), ["AL001"])
        self.assertEqual(self.codes(client.get("/api/problems/?status=attempted")), ["AL002"])
        self.assertEqual(self.codes(client.get("/api/problems/?status=unsolved")), ["AL002", "AL003"])
        row = client.get("/api/problems/").data["results"][0]
        self.assertEqual(row["user_status"], "solved")
        self.assertEqual(row["acceptance_rate"], 100.0)
        self.assertEqual(row["solved_count"], 1)

    def test_detail_shows_only_samples(self):
        res = self.client.get("/api/problems/al001/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["samples"], [{"input": "1 2\n", "output": "3\n"}])
        body = res.content.decode()
        self.assertNotIn("5 5", body)  # hidden test input never leaves the server
        self.assertNotIn("test_cases", res.data)

    def test_hidden_problem_404_for_public_but_visible_to_staff(self):
        self.assertEqual(self.client.get("/api/problems/AL004/").status_code, 404)
        staff = make_user("admin", staff=True)
        self.assertEqual(self.auth(staff).get("/api/problems/AL004/").status_code, 200)

    def test_problems_are_read_only_via_api(self):
        res = self.auth(make_user("admin", staff=True)).post("/api/problems/", {"code": "AL009"}, format="json")
        self.assertEqual(res.status_code, 405)

    def test_tags_endpoint_counts_visible_problems(self):
        res = self.client.get("/api/tags/")
        counts = {t["slug"]: t["problem_count"] for t in res.data}
        self.assertEqual(counts["graflar"], 2)


class AdminTestUploadTests(APITest):
    def test_zip_upload_creates_tests(self):
        admin = make_user("root", staff=True, is_superuser=True)
        self.client.force_login(admin)
        problem = make_problem("AL010")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            for i in (1, 2, 10):
                zf.writestr(f"tests/{i}.in", f"{i}\r\n")
                zf.writestr(f"tests/{i}.out", f"{i * 2}\n")
        upload = SimpleUploadedFile("tests.zip", buf.getvalue(), content_type="application/zip")
        res = self.client.post(f"/admin/problems/problem/{problem.pk}/upload-tests/", {"archive": upload, "replace": "on", "samples": 1})
        self.assertEqual(res.status_code, 302)
        tests = list(problem.test_cases.order_by("order"))
        self.assertEqual([t.input_data for t in tests], ["1\n", "2\n", "10\n"])
        self.assertEqual([t.is_sample for t in tests], [True, False, False])

    def test_zip_with_missing_pair_is_rejected(self):
        admin = make_user("root", staff=True, is_superuser=True)
        self.client.force_login(admin)
        problem = make_problem("AL011")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("1.in", "1")
        res = self.client.post(f"/admin/problems/problem/{problem.pk}/upload-tests/",
                               {"archive": SimpleUploadedFile("t.zip", buf.getvalue())})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Juftligi yo")
        self.assertEqual(problem.test_cases.count(), 2)

    def test_admin_pages_render(self):
        admin = make_user("root", staff=True, is_superuser=True)
        self.client.force_login(admin)
        problem = make_problem("AL012")
        for url in ["/admin/", "/admin/problems/problem/", f"/admin/problems/problem/{problem.pk}/change/",
                    "/admin/problems/problem/add/", "/admin/submissions/submission/", "/admin/contests/contest/add/",
                    "/admin/accounts/user/", "/admin/notifications/announcement/", "/admin/rankings/ratinghistory/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_non_staff_cannot_access_admin(self):
        self.client.force_login(make_user("bob"))
        res = self.client.get("/admin/problems/problem/")
        self.assertEqual(res.status_code, 302)


class SampleDataTests(TestCase):
    def test_every_sample_problem_has_consistent_tests(self):
        self.assertGreaterEqual(len([p for p in PROBLEMS if p.get("public", True)]), 15)
        for spec in PROBLEMS:
            tests = build_tests(spec)
            self.assertTrue(any(s for *_, s in tests), spec["code"])
            self.assertGreaterEqual(sum(1 for *_, s in tests if not s), 3, spec["code"])
            for inp, out, _ in tests:
                self.assertTrue(out.strip(), spec["code"])
