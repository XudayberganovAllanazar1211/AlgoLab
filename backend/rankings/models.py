from django.conf import settings
from django.db import models


class RatingHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="rating_history", verbose_name="foydalanuvchi")
    contest = models.ForeignKey("contests.Contest", on_delete=models.CASCADE, related_name="rating_changes", verbose_name="musobaqa")
    rank = models.PositiveIntegerField("o'rin")
    old_rating = models.IntegerField("eski reyting")
    new_rating = models.IntegerField("yangi reyting")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["user", "created_at"]
        verbose_name = "reyting tarixi"
        verbose_name_plural = "reyting tarixi"
        constraints = [models.UniqueConstraint(fields=["user", "contest"], name="unique_rating_change")]

    @property
    def delta(self):
        return self.new_rating - self.old_rating

    def __str__(self):
        return f"{self.user}: {self.old_rating} -> {self.new_rating} ({self.contest})"
