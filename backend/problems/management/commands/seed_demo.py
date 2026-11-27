"""Load the bundled sample problems, demo users, contests and submissions.

    python manage.py seed_demo                 # problems + demo users/contests
    python manage.py seed_demo --problems-only # just the problemset

Demo submissions are created as PENDING with real source code; the judge
worker evaluates them like any other submission (no verdict is faked).
After the queue is processed, run ``python manage.py apply_ratings`` to apply
ratings for the finished sample contest.
"""
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from contests.models import Contest, ContestParticipant, ContestProblem
from contests.scoring import recompute_standings
from notifications.models import Announcement
from problems.models import Problem, ProblemTag, Tag, TestCase
from problems.sample_data import CPP_SOLUTIONS, PROBLEMS, as_submission, build_tests
from submissions.models import Submission
from submissions.queue import enqueue

User = get_user_model()

DEMO_USERS = [
    ("aziza", "Aziza Karimova", "Toshkent"),
    ("bekzod", "Bekzod Rahimov", "Samarqand"),
    ("dilshod", "Dilshod Yusupov", "Buxoro"),
    ("malika", "Malika Tursunova", "Namangan"),
    ("sardor", "Sardor Aliyev", "Farg'ona"),
    ("nodira", "Nodira Ergasheva", "Xiva"),
]

WRONG = "print(0)\n"
TLE = "while True:\n    pass\n"
SYNTAX = "def solve(:\n    pass\n"


class Command(BaseCommand):
    help = "AlgoLab namunaviy ma'lumotlarini yuklash"

    def add_arguments(self, parser):
        parser.add_argument("--problems-only", action="store_true")
        parser.add_argument("--demo-password", default=None, help="Demo foydalanuvchilar paroli (default: tasodifiy)")

    def handle(self, *args, **opts):
        self.load_problems()
        if opts["problems_only"]:
            return
        if Contest.objects.filter(title__startswith="AlgoLab Kuz Raundi").exists():
            self.stdout.write("Demo musobaqalar allaqachon mavjud, o'tkazib yuborildi.")
            return
        password = opts["demo_password"] or secrets.token_urlsafe(9)
        with transaction.atomic():
            users = self.create_users(password)
            subs = self.create_contests_and_submissions(users)
        for sub_id in subs:
            enqueue("submission", sub_id)
        self.stdout.write(self.style.SUCCESS(f"{len(users)} ta demo foydalanuvchi, 3 ta musobaqa, {len(subs)} ta yuborish yaratildi."))
        self.stdout.write(f"Demo foydalanuvchilar paroli: {password}")
        self.stdout.write("Judge yuborishlarni tekshirgandan so'ng: python manage.py apply_ratings")

    @transaction.atomic
    def load_problems(self):
        author = User.objects.filter(is_superuser=True).order_by("id").first()
        created = 0
        for spec in PROBLEMS:
            problem, was_created = Problem.objects.update_or_create(
                code=spec["code"],
                defaults={
                    "title": spec["title"], "difficulty": spec["difficulty"], "statement": spec["statement"],
                    "input_spec": spec["input_spec"], "output_spec": spec["output_spec"],
                    "constraints": spec["constraints"], "notes": spec["notes"], "time_limit_ms": spec["time"],
                    "memory_limit_mb": spec["memory"], "checker": spec.get("checker", "tokens"),
                    "is_public": spec.get("public", True), "author": author,
                },
            )
            created += was_created
            ProblemTag.objects.filter(problem=problem).delete()
            for name in spec["tags"]:
                tag, _ = Tag.objects.get_or_create(name=name)
                ProblemTag.objects.create(problem=problem, tag=tag)
            problem.test_cases.all().delete()
            TestCase.objects.bulk_create([
                TestCase(problem=problem, order=i, input_data=inp, output_data=out, is_sample=sample)
                for i, (inp, out, sample) in enumerate(build_tests(spec), start=1)
            ])
        self.stdout.write(self.style.SUCCESS(f"{len(PROBLEMS)} ta masala yuklandi ({created} ta yangi)."))

    def create_users(self, password):
        users = {}
        for username, full_name, city in DEMO_USERS:
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User.objects.create_user(username=username, email=f"{username}@demo.algolab.uz", password=password)
            user.profile.full_name, user.profile.city, user.profile.country = full_name, city, "O'zbekiston"
            user.profile.save()
            users[username] = user
        return users

    def _submit(self, user, code, source, language="python", contest=None, participant=None, at=None):
        problem = Problem.objects.get(code=code)
        sub = Submission.objects.create(user=user, problem=problem, contest=contest, participant=participant,
                                        language=language, source_code=source)
        if at is not None:
            Submission.objects.filter(pk=sub.pk).update(created_at=at)
        return sub.pk

    def create_contests_and_submissions(self, users):
        now = timezone.now().replace(second=0, microsecond=0)
        ids = []

        # 1. Finished, rated contest -------------------------------------------------
        start = (now - timedelta(days=14)).replace(hour=9, minute=0)
        past = Contest.objects.create(
            title="AlgoLab Kuz Raundi #1", start_time=start, end_time=start + timedelta(hours=2), is_rated=True,
            description="AlgoLab platformasining birinchi ochiq raundi. To'rtta masala, 2 soat.\n\nBallar har daqiqada kamayadi, noto'g'ri urinishlar uchun 50 ball jarima beriladi.",
        )
        for label, code, pts in (("A", "AL001", 500), ("B", "AL004", 1000), ("C", "AL007", 1500), ("D", "AL010", 2000)):
            ContestProblem.objects.create(contest=past, problem=Problem.objects.get(code=code), label=label, points=pts)
        plan = {
            # user: [(problem, minute, kind)]
            "aziza": [("AL001", 3, "ok"), ("AL004", 9, "ok"), ("AL007", 25, "ok"), ("AL010", 48, "cpp")],
            "bekzod": [("AL001", 5, "cpp"), ("AL004", 14, "wrong"), ("AL004", 19, "ok"), ("AL007", 41, "ok")],
            "dilshod": [("AL001", 4, "ok"), ("AL007", 30, "tle"), ("AL007", 52, "ok"), ("AL010", 95, "ok")],
            "malika": [("AL001", 7, "syntax"), ("AL001", 9, "ok"), ("AL004", 22, "ok")],
            "sardor": [("AL001", 12, "wrong"), ("AL001", 15, "ok")],
            "nodira": [("AL004", 33, "ok"), ("AL001", 40, "ok"), ("AL010", 70, "wrong")],
        }
        for username, attempts in plan.items():
            user = users[username]
            part = ContestParticipant.objects.create(contest=past, user=user, start_time=past.start_time)
            ContestParticipant.objects.filter(pk=part.pk).update(registered_at=start - timedelta(days=1))
            for code, minute, kind in attempts:
                ids.append(self._submit(user, code, *self._source(code, kind), contest=past, participant=part,
                                        at=start + timedelta(minutes=minute, seconds=20)))

        # 2. Running weekly contest -------------------------------------------------
        running = Contest.objects.create(
            title="AlgoLab Haftalik Raund #2", start_time=now - timedelta(hours=1), end_time=now + timedelta(days=6),
            is_rated=False,
            description="Bir hafta davom etadigan amaliyot raundi. Reytingga ta'sir qilmaydi. Masalalar raund tugagandan keyin arxivga qo'shiladi.",
        )
        for label, code, pts in (("A", "AL002", 500), ("B", "AL016", 1000), ("C", "AL017", 1500)):
            ContestProblem.objects.create(contest=running, problem=Problem.objects.get(code=code), label=label, points=pts)
        for username, attempts in {
            "aziza": [("AL002", 5, "ok"), ("AL016", 20, "ok")],
            "bekzod": [("AL002", 8, "cpp"), ("AL017", 30, "wrong")],
            "malika": [("AL002", 15, "ok")],
        }.items():
            part = ContestParticipant.objects.create(contest=running, user=users[username], start_time=running.start_time)
            for code, minute, kind in attempts:
                ids.append(self._submit(users[username], code, *self._source(code, kind), contest=running,
                                        participant=part, at=running.start_time + timedelta(minutes=minute)))

        # 3. Upcoming contest ---------------------------------------------------------
        up_start = (now + timedelta(days=3)).replace(hour=14, minute=0)
        upcoming = Contest.objects.create(
            title="AlgoLab Qish Raundi #3", start_time=up_start, end_time=up_start + timedelta(hours=2, minutes=30),
            is_rated=True,
            description="Graflar va daraxtlarga bag'ishlangan reytingli raund. Ro'yxatdan oldindan o'ting.",
        )
        for label, code, pts in (("A", "AL003", 500), ("B", "AL018", 1500)):
            ContestProblem.objects.create(contest=upcoming, problem=Problem.objects.get(code=code), label=label, points=pts)
        for username in ("aziza", "dilshod", "nodira"):
            ContestParticipant.objects.create(contest=upcoming, user=users[username], start_time=upcoming.start_time)

        # Practice submissions in the problemset ---------------------------------------
        practice = [
            ("aziza", "AL006", "ok"), ("aziza", "AL012", "ok"), ("bekzod", "AL005", "ok"), ("bekzod", "AL008", "wrong"),
            ("bekzod", "AL008", "ok"), ("dilshod", "AL009", "ok"), ("dilshod", "AL013", "ok"), ("malika", "AL003", "ok"),
            ("malika", "AL011", "tle"), ("sardor", "AL002", "cpp"), ("sardor", "AL014", "ok"), ("nodira", "AL015", "ok"),
            ("nodira", "AL005", "wrong"),
        ]
        for i, (username, code, kind) in enumerate(practice):
            ids.append(self._submit(users[username], code, *self._source(code, kind), at=now - timedelta(hours=30 - i)))

        Announcement.objects.create(
            title="AlgoLab'ga xush kelibsiz!",
            body="Platformada 15 dan ortiq original masala, haftalik raundlar va reyting tizimi mavjud. Yechimlarni Python yoki C++ tilida yuboring.",
        )
        Announcement.objects.create(
            title="Haftalik raund boshlandi", contest=running,
            body="B masalada n juda katta bo'lishi mumkin — butun sonlar bilan ishlashda ehtiyot bo'ling.",
        )
        for contest in (past, running, upcoming):
            recompute_standings(contest)
        return ids

    def _source(self, code, kind):
        if kind == "ok":
            return as_submission(code), "python"
        if kind == "cpp":
            return CPP_SOLUTIONS[code], "cpp"
        return {"wrong": WRONG, "tle": TLE, "syntax": SYNTAX}[kind], "python"
