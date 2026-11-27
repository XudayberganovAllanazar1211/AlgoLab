"""Submission privacy rules.

* Staff can see everything.
* Owners can always see their own submissions, including source code.
* Everyone else sees a submission in lists unless
  - it belongs to a contest participation that is still in progress
    (official contest still running, or a virtual run still active), or
  - its author disabled ``show_submissions_publicly``.
* Source code of someone else's visible submission is shown only to users who
  have themselves solved (AC) that problem.
"""
from django.db.models import DateTimeField, ExpressionWrapper, F, Q
from django.utils import timezone

from .models import Submission, Verdict


def with_participation_end(qs):
    return qs.annotate(
        participation_end=ExpressionWrapper(
            F("participant__start_time") + (F("contest__end_time") - F("contest__start_time")),
            output_field=DateTimeField(),
        )
    )


def visible_submissions(qs, user):
    if user and user.is_authenticated and user.is_staff:
        return qs
    qs = with_participation_end(qs)
    hidden = Q(participant__isnull=False, participation_end__gt=timezone.now()) | Q(
        user__profile__show_submissions_publicly=False
    )
    public_ids = qs.exclude(hidden).values("id")
    condition = Q(id__in=public_ids)
    if user and user.is_authenticated:
        condition |= Q(user=user)
    return qs.filter(condition)


def can_view_source(submission, user):
    if not (user and user.is_authenticated):
        return False
    if user.is_staff or submission.user_id == user.pk:
        return True
    if not visible_submissions(Submission.objects.filter(pk=submission.pk), user).exists():
        return False
    return Submission.objects.filter(user=user, problem_id=submission.problem_id, verdict=Verdict.AC).exists()
