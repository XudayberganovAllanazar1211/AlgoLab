from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from contests.models import Contest
from rankings.rating import RatingError, apply_contest_ratings


class Command(BaseCommand):
    help = "Tugagan reytingli musobaqalar uchun reytinglarni hisoblash"

    def add_arguments(self, parser):
        parser.add_argument("contest_ids", nargs="*", type=int)

    def handle(self, *args, contest_ids, **opts):
        if contest_ids:
            contests = Contest.objects.filter(pk__in=contest_ids)
            if contests.count() != len(set(contest_ids)):
                raise CommandError("Ba'zi musobaqalar topilmadi.")
        else:
            contests = Contest.objects.filter(is_rated=True, rating_applied=False, end_time__lte=timezone.now())
        for contest in contests.order_by("end_time"):
            try:
                n = apply_contest_ratings(contest)
                self.stdout.write(self.style.SUCCESS(f"{contest}: {n} ta ishtirokchi reytingi yangilandi."))
            except RatingError as exc:
                self.stdout.write(self.style.WARNING(f"{contest}: {exc}"))
