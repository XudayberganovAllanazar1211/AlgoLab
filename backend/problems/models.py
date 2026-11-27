from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from django.utils.text import slugify


class Tag(models.Model):
    name = models.CharField("nomi", max_length=50, unique=True)
    slug = models.SlugField("slug", max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "teg"
        verbose_name_plural = "teglar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:60]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ProblemQuerySet(models.QuerySet):
    def visible(self):
        """Problems anyone may see in the problemset.

        A problem is visible when it is marked public, or when it belonged to a
        contest that has already finished (contest problems are revealed
        automatically after the contest ends).
        """
        from contests.models import ContestProblem

        finished = ContestProblem.objects.filter(problem=OuterRef("pk"), contest__end_time__lte=timezone.now())
        return self.filter(Q(is_public=True) | Q(Exists(finished)))


class Problem(models.Model):
    CHECKER_TOKENS = "tokens"
    CHECKER_LINES = "lines"
    CHECKER_FLOAT = "float"
    CHECKER_CHOICES = [
        (CHECKER_TOKENS, "Tokenlar bo'yicha (bo'shliqlar e'tiborsiz)"),
        (CHECKER_LINES, "Qatorlar bo'yicha (qator oxiridagi bo'shliqlar e'tiborsiz)"),
        (CHECKER_FLOAT, "Haqiqiy sonlar (1e-6 aniqlik)"),
    ]

    code = models.CharField(
        "kod", max_length=10, unique=True,
        validators=[RegexValidator(r"^AL\d{3,6}$", "Kod 'AL' va 3-6 raqamdan iborat bo'lishi kerak, masalan AL001.")],
    )
    title = models.CharField("sarlavha", max_length=120)
    difficulty = models.PositiveIntegerField(
        "qiyinlik", default=800, validators=[MinValueValidator(800), MaxValueValidator(3500)],
        help_text="800 dan 3500 gacha, 100 qadam bilan.",
    )
    statement = models.TextField("shart")
    input_spec = models.TextField("kiruvchi ma'lumotlar")
    output_spec = models.TextField("chiquvchi ma'lumotlar")
    constraints = models.TextField("cheklovlar", blank=True)
    notes = models.TextField("izoh", blank=True, help_text="Namuna testlar uchun tushuntirish.")
    time_limit_ms = models.PositiveIntegerField(
        "vaqt limiti (ms)", default=1000, validators=[MinValueValidator(100), MaxValueValidator(10000)]
    )
    memory_limit_mb = models.PositiveIntegerField(
        "xotira limiti (MB)", default=256, validators=[MinValueValidator(16), MaxValueValidator(1024)]
    )
    checker = models.CharField("tekshiruvchi", max_length=10, choices=CHECKER_CHOICES, default=CHECKER_TOKENS)
    tags = models.ManyToManyField(Tag, through="ProblemTag", related_name="problems", blank=True, verbose_name="teglar")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="authored_problems", verbose_name="muallif",
    )
    is_public = models.BooleanField(
        "ommaviy", default=True,
        help_text="O'chirilgan bo'lsa, masala faqat musobaqa davomida va musobaqa tugagandan keyin ko'rinadi.",
    )
    created_at = models.DateTimeField("yaratilgan sana", auto_now_add=True)
    updated_at = models.DateTimeField("yangilangan sana", auto_now=True)

    objects = ProblemQuerySet.as_manager()

    class Meta:
        ordering = ["code"]
        verbose_name = "masala"
        verbose_name_plural = "masalalar"
        indexes = [models.Index(fields=["difficulty"]), models.Index(fields=["-created_at"])]

    def __str__(self):
        return f"{self.code}. {self.title}"

    @staticmethod
    def next_code():
        last = Problem.objects.order_by("-code").values_list("code", flat=True).first()
        number = int(last[2:]) + 1 if last else 1
        return f"AL{number:03d}"


class ProblemTag(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE)
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "masala tegi"
        verbose_name_plural = "masala teglari"
        constraints = [models.UniqueConstraint(fields=["problem", "tag"], name="unique_problem_tag")]

    def __str__(self):
        return f"{self.problem.code} - {self.tag.name}"


class TestCase(models.Model):
    """A judge test. Only tests with ``is_sample=True`` are ever shown publicly."""

    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="test_cases", verbose_name="masala")
    order = models.PositiveIntegerField("tartib raqami", default=1)
    input_data = models.TextField("kirish", blank=True)
    output_data = models.TextField("kutilgan chiqish", blank=True)
    is_sample = models.BooleanField("namuna", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["problem", "order", "id"]
        verbose_name = "test"
        verbose_name_plural = "testlar"
        indexes = [models.Index(fields=["problem", "order"])]

    def __str__(self):
        return f"{self.problem.code} #{self.order}{' (namuna)' if self.is_sample else ''}"
