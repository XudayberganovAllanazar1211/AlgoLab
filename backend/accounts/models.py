from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

username_validator = RegexValidator(
    r"^[A-Za-z0-9_.-]{3,32}$",
    "Foydalanuvchi nomi 3-32 belgidan iborat bo'lishi va faqat lotin harflari, raqamlar, '_', '.', '-' dan tashkil topishi kerak.",
)

# Rank titles, in ascending order of the minimum rating required.
RANKS = [
    (0, "Yangi boshlovchi", "newbie"),
    (1200, "O'quvchi", "pupil"),
    (1400, "Tajribali", "specialist"),
    (1600, "Mutaxassis", "expert"),
    (1900, "Nomzod usta", "candidate"),
    (2100, "Usta", "master"),
    (2400, "Grossmeyster", "grandmaster"),
]


def rank_for(rating, rated=True):
    """Return ``(title, key)`` for a rating. Users without rated contests are unrated."""
    if not rated:
        return "Reytingsiz", "unrated"
    title, key = RANKS[0][1], RANKS[0][2]
    for minimum, t, k in RANKS:
        if rating >= minimum:
            title, key = t, k
    return title, key


class AlgoLabUserManager(UserManager):
    def get_by_natural_key(self, username):
        # Case-insensitive login by username.
        return self.get(username__iexact=username)


class User(AbstractUser):
    username = models.CharField(
        "foydalanuvchi nomi", max_length=32, unique=True, validators=[username_validator],
        error_messages={"unique": "Bu foydalanuvchi nomi band."},
    )
    email = models.EmailField("elektron pochta", unique=True, error_messages={"unique": "Bu email allaqachon ro'yxatdan o'tgan."})

    objects = AlgoLabUserManager()

    class Meta:
        verbose_name = "foydalanuvchi"
        verbose_name_plural = "foydalanuvchilar"
        constraints = [
            models.UniqueConstraint(Lower("username"), name="user_username_ci_unique"),
            models.UniqueConstraint(Lower("email"), name="user_email_ci_unique"),
        ]

    def __str__(self):
        return self.username


def avatar_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"avatars/{instance.user_id}.{ext}"


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    full_name = models.CharField("to'liq ism", max_length=80, blank=True)
    bio = models.TextField("o'zi haqida", max_length=500, blank=True)
    country = models.CharField("mamlakat", max_length=60, blank=True)
    city = models.CharField("shahar", max_length=60, blank=True)
    organization = models.CharField("tashkilot", max_length=100, blank=True)
    avatar = models.ImageField("avatar", upload_to=avatar_path, blank=True)
    # Ratings are only ever changed by the rating calculation in ``rankings``.
    rating = models.IntegerField("reyting", default=settings.INITIAL_RATING, db_index=True)
    max_rating = models.IntegerField("eng yuqori reyting", default=settings.INITIAL_RATING)
    rated_contests = models.PositiveIntegerField("reytingli musobaqalar", default=0)
    show_submissions_publicly = models.BooleanField("yuborishlarni ommaga ko'rsatish", default=True)

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profillar"

    def __str__(self):
        return f"{self.user.username} profili"

    @property
    def rank(self):
        return rank_for(self.rating, self.rated_contests > 0)
