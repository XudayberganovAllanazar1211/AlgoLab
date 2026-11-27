from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone


class Contest(models.Model):
    STATUS_UPCOMING = "upcoming"
    STATUS_RUNNING = "running"
    STATUS_FINISHED = "finished"

    title = models.CharField("nomi", max_length=120)
    description = models.TextField("tavsif", blank=True)
    start_time = models.DateTimeField("boshlanish vaqti", db_index=True)
    end_time = models.DateTimeField("tugash vaqti", db_index=True)
    is_public = models.BooleanField("ommaviy", default=True)
    is_rated = models.BooleanField("reytingli", default=True)
    rating_applied = models.BooleanField("reyting hisoblangan", default=False, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="created_contests", verbose_name="yaratuvchi",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_time"]
        verbose_name = "musobaqa"
        verbose_name_plural = "musobaqalar"
        constraints = [
            models.CheckConstraint(condition=models.Q(end_time__gt=models.F("start_time")), name="contest_end_after_start"),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError({"end_time": "Tugash vaqti boshlanish vaqtidan keyin bo'lishi kerak."})
            if self.end_time - self.start_time > timezone.timedelta(days=14):
                raise ValidationError({"end_time": "Musobaqa davomiyligi 14 kundan oshmasligi kerak."})

    @property
    def duration(self):
        return self.end_time - self.start_time

    def status_at(self, moment=None):
        moment = moment or timezone.now()
        if moment < self.start_time:
            return self.STATUS_UPCOMING
        if moment < self.end_time:
            return self.STATUS_RUNNING
        return self.STATUS_FINISHED

    @property
    def status(self):
        return self.status_at()


class ContestProblem(models.Model):
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="contest_problems", verbose_name="musobaqa")
    problem = models.ForeignKey("problems.Problem", on_delete=models.PROTECT, related_name="contest_entries", verbose_name="masala")
    label = models.CharField("belgi", max_length=3, validators=[RegexValidator(r"^[A-Z][0-9]?$", "Belgi A, B, ..., yoki A1 ko'rinishida bo'lishi kerak.")])
    points = models.PositiveIntegerField("ball", default=500, validators=[MinValueValidator(100), MaxValueValidator(5000)])

    class Meta:
        ordering = ["contest", "label"]
        verbose_name = "musobaqa masalasi"
        verbose_name_plural = "musobaqa masalalari"
        constraints = [
            models.UniqueConstraint(fields=["contest", "label"], name="unique_contest_label"),
            models.UniqueConstraint(fields=["contest", "problem"], name="unique_contest_problem"),
        ]

    def __str__(self):
        return f"{self.label}. {self.problem.title}"


class ContestParticipant(models.Model):
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="participants", verbose_name="musobaqa")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="contest_participations", verbose_name="foydalanuvchi")
    is_virtual = models.BooleanField("virtual", default=False)
    # For official participants this equals the contest start; for virtual
    # participants it is the moment they started their virtual run.
    start_time = models.DateTimeField("boshlagan vaqti")
    registered_at = models.DateTimeField("ro'yxatdan o'tgan vaqti", auto_now_add=True)

    class Meta:
        ordering = ["contest", "registered_at"]
        verbose_name = "ishtirokchi"
        verbose_name_plural = "ishtirokchilar"
        constraints = [
            models.UniqueConstraint(fields=["contest", "user", "is_virtual"], name="unique_participation"),
        ]

    def __str__(self):
        return f"{self.user} @ {self.contest}{' (virtual)' if self.is_virtual else ''}"

    @property
    def end_time(self):
        return self.start_time + self.contest.duration

    def is_active(self, moment=None):
        moment = moment or timezone.now()
        return self.start_time <= moment < self.end_time


class ContestStanding(models.Model):
    """Cached, server-computed scoreboard row. Rebuilt by ``contests.scoring``."""

    participant = models.OneToOneField(ContestParticipant, on_delete=models.CASCADE, related_name="standing")
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name="standings")
    score = models.IntegerField("ball", default=0)
    penalty = models.IntegerField("jarima (daqiqa)", default=0)
    solved = models.PositiveIntegerField("yechilgan", default=0)
    rank = models.PositiveIntegerField("o'rin", default=0)
    problem_results = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["contest", "rank"]
        verbose_name = "natijalar jadvali qatori"
        verbose_name_plural = "natijalar jadvali"
        indexes = [models.Index(fields=["contest", "rank"])]
