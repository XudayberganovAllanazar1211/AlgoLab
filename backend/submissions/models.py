from django.conf import settings
from django.db import models


class Language(models.TextChoices):
    PYTHON = "python", "Python 3"
    CPP = "cpp", "C++17 (GCC)"


class Verdict(models.TextChoices):
    PENDING = "PENDING", "Navbatda"
    RUNNING = "RUNNING", "Tekshirilmoqda"
    AC = "AC", "Qabul qilindi"
    WA = "WA", "Noto'g'ri javob"
    TLE = "TLE", "Vaqt limiti oshdi"
    MLE = "MLE", "Xotira limiti oshdi"
    RE = "RE", "Ijro xatosi"
    CE = "CE", "Kompilyatsiya xatosi"
    SE = "SE", "Tizim xatosi"


FINAL_VERDICTS = {Verdict.AC, Verdict.WA, Verdict.TLE, Verdict.MLE, Verdict.RE, Verdict.CE, Verdict.SE}
# Verdicts that count as a "wrong attempt" for contest scoring.
PENALTY_VERDICTS = {Verdict.WA, Verdict.TLE, Verdict.MLE, Verdict.RE}


class Submission(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions", verbose_name="foydalanuvchi")
    problem = models.ForeignKey("problems.Problem", on_delete=models.CASCADE, related_name="submissions", verbose_name="masala")
    contest = models.ForeignKey(
        "contests.Contest", on_delete=models.SET_NULL, null=True, blank=True, related_name="submissions", verbose_name="musobaqa"
    )
    participant = models.ForeignKey(
        "contests.ContestParticipant", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="submissions", verbose_name="ishtirokchi",
    )
    language = models.CharField("dasturlash tili", max_length=10, choices=Language.choices)
    source_code = models.TextField("manba kodi")
    verdict = models.CharField("natija", max_length=10, choices=Verdict.choices, default=Verdict.PENDING, db_index=True)
    time_ms = models.PositiveIntegerField("vaqt (ms)", null=True, blank=True)
    memory_kb = models.PositiveIntegerField("xotira (KB)", null=True, blank=True)
    failed_test = models.PositiveIntegerField("xato test", null=True, blank=True)
    tests_passed = models.PositiveIntegerField("o'tgan testlar", default=0)
    tests_total = models.PositiveIntegerField("jami testlar", default=0)
    compile_output = models.TextField("kompilyator xabari", blank=True)
    error_message = models.TextField("tizim xabari", blank=True)
    created_at = models.DateTimeField("yuborilgan vaqt", auto_now_add=True, db_index=True)
    judging_started_at = models.DateTimeField(null=True, blank=True)
    judged_at = models.DateTimeField("tekshirilgan vaqt", null=True, blank=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "yuborish"
        verbose_name_plural = "yuborishlar"
        indexes = [
            models.Index(fields=["user", "problem", "verdict"]),
            models.Index(fields=["problem", "verdict"]),
            models.Index(fields=["contest", "created_at"]),
            models.Index(fields=["verdict", "created_at"]),
        ]

    def __str__(self):
        return f"#{self.pk} {self.user} {self.problem.code} {self.verdict}"

    @property
    def is_final(self):
        return self.verdict in FINAL_VERDICTS


class SubmissionResult(models.Model):
    """Per-test outcome. Never stores test data, only public statistics."""

    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name="results")
    test_case = models.ForeignKey("problems.TestCase", on_delete=models.SET_NULL, null=True, blank=True)
    test_number = models.PositiveIntegerField("test raqami")
    verdict = models.CharField("natija", max_length=10, choices=Verdict.choices)
    time_ms = models.PositiveIntegerField("vaqt (ms)", default=0)
    memory_kb = models.PositiveIntegerField("xotira (KB)", default=0)

    class Meta:
        ordering = ["submission", "test_number"]
        verbose_name = "test natijasi"
        verbose_name_plural = "test natijalari"
        constraints = [models.UniqueConstraint(fields=["submission", "test_number"], name="unique_result_per_test")]


class RunStatus(models.TextChoices):
    PENDING = "PENDING", "Navbatda"
    RUNNING = "RUNNING", "Bajarilmoqda"
    OK = "OK", "Muvaffaqiyatli"
    TLE = "TLE", "Vaqt limiti oshdi"
    MLE = "MLE", "Xotira limiti oshdi"
    RE = "RE", "Ijro xatosi"
    CE = "CE", "Kompilyatsiya xatosi"
    SE = "SE", "Tizim xatosi"


class CustomRun(models.Model):
    """Ad-hoc execution with user-provided input. Never affects ratings or history."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="custom_runs")
    problem = models.ForeignKey("problems.Problem", on_delete=models.SET_NULL, null=True, blank=True)
    language = models.CharField(max_length=10, choices=Language.choices)
    source_code = models.TextField()
    input_data = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=RunStatus.choices, default=RunStatus.PENDING, db_index=True)
    stdout = models.TextField(blank=True)
    stderr = models.TextField(blank=True)
    compile_output = models.TextField(blank=True)
    exit_code = models.IntegerField(null=True, blank=True)
    time_ms = models.PositiveIntegerField(null=True, blank=True)
    memory_kb = models.PositiveIntegerField(null=True, blank=True)
    time_limit_ms = models.PositiveIntegerField(default=2000)
    memory_limit_mb = models.PositiveIntegerField(default=256)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    judging_started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "maxsus ishga tushirish"
        verbose_name_plural = "maxsus ishga tushirishlar"
