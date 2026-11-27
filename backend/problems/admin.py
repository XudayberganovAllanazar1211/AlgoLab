import re
import zipfile

from django import forms
from django.contrib import admin, messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from .models import Problem, ProblemTag, Tag, TestCase

MAX_TEST_FILE_BYTES = 16 * 1024 * 1024
MAX_ZIP_TOTAL_BYTES = 64 * 1024 * 1024


def _decode(raw, name):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise forms.ValidationError(f"{name}: fayl UTF-8 kodlashda emas.")
    return text.replace("\r\n", "\n").replace("\r", "\n")


class TestCaseForm(forms.ModelForm):
    input_file = forms.FileField(label="Kirish fayli", required=False, help_text="Ixtiyoriy: matn o'rniga fayl yuklang.")
    output_file = forms.FileField(label="Chiqish fayli", required=False)

    class Meta:
        model = TestCase
        fields = ["order", "is_sample", "input_data", "output_data", "input_file", "output_file"]
        widgets = {
            "input_data": forms.Textarea(attrs={"rows": 4, "cols": 60, "style": "font-family: monospace"}),
            "output_data": forms.Textarea(attrs={"rows": 4, "cols": 60, "style": "font-family: monospace"}),
        }

    def clean(self):
        data = super().clean()
        for file_field, text_field in (("input_file", "input_data"), ("output_file", "output_data")):
            upload = data.get(file_field)
            if upload:
                if upload.size > MAX_TEST_FILE_BYTES:
                    raise forms.ValidationError("Test fayli 16 MB dan oshmasligi kerak.")
                data[text_field] = _decode(upload.read(), upload.name)
        return data


class TestCaseInline(admin.StackedInline):
    model = TestCase
    form = TestCaseForm
    extra = 0
    ordering = ["order", "id"]


class ProblemTagInline(admin.TabularInline):
    model = ProblemTag
    extra = 1
    autocomplete_fields = ["tag"]
    verbose_name = "teg"
    verbose_name_plural = "teglar"


class ZipUploadForm(forms.Form):
    archive = forms.FileField(
        label="ZIP arxiv",
        help_text="Arxivda 1.in/1.out, 2.in/2.out ... (yoki .ans) juftliklari bo'lishi kerak.",
    )
    replace = forms.BooleanField(label="Mavjud yashirin testlarni almashtirish", required=False, initial=True)
    samples = forms.IntegerField(
        label="Namuna testlar soni", min_value=0, initial=0, required=False,
        help_text="Arxivdagi birinchi N ta test namuna sifatida belgilanadi.",
    )

    def clean_archive(self):
        upload = self.cleaned_data["archive"]
        try:
            archive = zipfile.ZipFile(upload)
        except zipfile.BadZipFile:
            raise forms.ValidationError("Fayl ZIP arxiv emas.")
        total = sum(info.file_size for info in archive.infolist())
        if total > MAX_ZIP_TOTAL_BYTES:
            raise forms.ValidationError("Arxivdagi fayllar hajmi 64 MB dan oshmasligi kerak.")
        inputs, outputs = {}, {}
        for info in archive.infolist():
            if info.is_dir():
                continue
            name = info.filename.rsplit("/", 1)[-1]
            match = re.fullmatch(r"(\d+)\.(in|out|ans|a)", name)
            if not match:
                continue
            number, ext = int(match.group(1)), match.group(2)
            text = _decode(archive.read(info), name)
            (inputs if ext == "in" else outputs)[number] = text
        if not inputs:
            raise forms.ValidationError("Arxivda N.in ko'rinishidagi fayllar topilmadi.")
        missing = sorted(set(inputs) ^ set(outputs))
        if missing:
            raise forms.ValidationError(f"Juftligi yo'q testlar: {', '.join(map(str, missing))}")
        return [(n, inputs[n], outputs[n]) for n in sorted(inputs)]


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ["code", "title", "difficulty", "time_limit_ms", "memory_limit_mb", "is_public", "test_count", "created_at"]
    list_filter = ["is_public", "tags", "checker"]
    search_fields = ["code", "title"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [ProblemTagInline, TestCaseInline]
    change_form_template = "admin/problems/problem/change_form.html"
    fieldsets = [
        (None, {"fields": ["code", "title", "difficulty", "author", "is_public"]}),
        ("Shart", {"fields": ["statement", "input_spec", "output_spec", "constraints", "notes"]}),
        ("Cheklovlar va tekshirish", {"fields": ["time_limit_ms", "memory_limit_mb", "checker"]}),
        ("Ma'lumot", {"fields": ["created_at", "updated_at"], "classes": ["collapse"]}),
    ]

    @admin.display(description="testlar")
    def test_count(self, obj):
        total = obj.test_cases.count()
        samples = obj.test_cases.filter(is_sample=True).count()
        return f"{total} ({samples} namuna)"

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial.setdefault("code", Problem.next_code())
        initial.setdefault("author", request.user.pk)
        return initial

    def get_urls(self):
        custom = [
            path("<int:pk>/upload-tests/", self.admin_site.admin_view(self.upload_tests_view), name="problems_problem_upload_tests"),
        ]
        return custom + super().get_urls()

    def upload_tests_view(self, request, pk):
        problem = get_object_or_404(Problem, pk=pk)
        if not self.has_change_permission(request, problem):
            messages.error(request, "Ruxsat yo'q.")
            return redirect("admin:problems_problem_changelist")
        form = ZipUploadForm(request.POST or None, request.FILES or None)
        if request.method == "POST" and form.is_valid():
            tests = form.cleaned_data["archive"]
            samples = form.cleaned_data.get("samples") or 0
            with transaction.atomic():
                if form.cleaned_data["replace"]:
                    problem.test_cases.all().delete()
                start = (problem.test_cases.order_by("-order").values_list("order", flat=True).first() or 0) + 1
                TestCase.objects.bulk_create([
                    TestCase(problem=problem, order=start + i, input_data=inp, output_data=out, is_sample=i < samples)
                    for i, (_, inp, out) in enumerate(tests)
                ])
            messages.success(request, f"{len(tests)} ta test yuklandi.")
            return redirect("admin:problems_problem_change", pk)
        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": problem,
            "form": form,
            "title": f"{problem.code} uchun testlarni yuklash",
        }
        return render(request, "admin/problems/problem/upload_tests.html", context)

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        if obj is not None:
            context["upload_tests_url"] = reverse("admin:problems_problem_upload_tests", args=[obj.pk])
        return super().render_change_form(request, context, add, change, form_url, obj)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "problem_count"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}

    @admin.display(description="masalalar soni")
    def problem_count(self, obj):
        return obj.problems.count()


@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    form = TestCaseForm
    list_display = ["problem", "order", "is_sample", "input_size", "output_size"]
    list_filter = ["is_sample", "problem"]
    search_fields = ["problem__code", "problem__title"]
    fields = ["problem", "order", "is_sample", "input_data", "output_data", "input_file", "output_file"]

    @admin.display(description="kirish hajmi")
    def input_size(self, obj):
        return format_html("{} B", len(obj.input_data.encode()))

    @admin.display(description="chiqish hajmi")
    def output_size(self, obj):
        return format_html("{} B", len(obj.output_data.encode()))
