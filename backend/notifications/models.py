from django.conf import settings
from django.db import models


class Announcement(models.Model):
    title = models.CharField("sarlavha", max_length=150)
    body = models.TextField("matn")
    contest = models.ForeignKey(
        "contests.Contest", on_delete=models.CASCADE, null=True, blank=True,
        related_name="announcements", verbose_name="musobaqa",
    )
    is_published = models.BooleanField("e'lon qilingan", default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField("yaratilgan vaqt", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "e'lon"
        verbose_name_plural = "e'lonlar"

    def __str__(self):
        return self.title


class Notification(models.Model):
    KIND_SYSTEM = "system"
    KIND_CONTEST = "contest"
    KIND_RATING = "rating"
    KIND_ANNOUNCEMENT = "announcement"
    KIND_CHOICES = [
        (KIND_SYSTEM, "Tizim"),
        (KIND_CONTEST, "Musobaqa"),
        (KIND_RATING, "Reyting"),
        (KIND_ANNOUNCEMENT, "E'lon"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField("turi", max_length=20, choices=KIND_CHOICES, default=KIND_SYSTEM)
    title = models.CharField("sarlavha", max_length=150)
    message = models.TextField("xabar", blank=True)
    link = models.CharField("havola", max_length=200, blank=True)
    is_read = models.BooleanField("o'qilgan", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "bildirishnoma"
        verbose_name_plural = "bildirishnomalar"
        indexes = [models.Index(fields=["user", "is_read", "-created_at"])]

    def __str__(self):
        return f"{self.user}: {self.title}"
