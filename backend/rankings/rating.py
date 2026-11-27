"""Rating calculation (Elo-based, modelled on the published Codeforces method).

Given the participants' current ratings ``r`` and their final places, for each
participant ``i``:

1. Expected place (seed):  seed_i = 1 + sum_{j != i} P(j beats i), where
   P(a beats b) = 1 / (1 + 10 ** ((r_b - r_a) / 400)).
2. Target place: m_i = sqrt(seed_i * place_i) (geometric mean of expected and
   actual place).
3. Find, by binary search, the rating R_i that would give seed m_i.
4. Raw change: d_i = (R_i - r_i) / 2.
5. Zero-sum correction: every change is shifted by -(sum d) / n - 1, so the
   total rating in the system does not inflate.
6. Top-player correction: for the s = min(n, 4 * round(sqrt(n))) highest rated
   participants the average change is pulled towards zero (clamped to
   [-10, 0]) and that shift is applied to everyone.

Only official participants with at least one judged submission are rated.
The calculation is pure (no database access); ``apply_contest_ratings``
persists it exactly once per contest inside a transaction.
"""
import math

from django.db import transaction
from django.utils import timezone


def win_probability(ra, rb):
    """Probability that a player rated ``ra`` places above one rated ``rb``."""
    return 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))


def _seed(rating, others):
    return 1.0 + sum(win_probability(o, rating) for o in others)


def calculate_deltas(participants):
    """``participants``: list of ``(key, rating, place)``. Returns ``{key: delta}``."""
    n = len(participants)
    if n < 2:
        return {key: 0 for key, _, _ in participants}

    ratings = [r for _, r, _ in participants]
    deltas = []
    for idx, (key, rating, place) in enumerate(participants):
        others = ratings[:idx] + ratings[idx + 1:]
        seed = _seed(rating, others)
        target = math.sqrt(seed * place)
        lo, hi = 1.0, 8000.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if _seed(mid, others) < target:
                hi = mid  # rating too high -> expected place too good
            else:
                lo = mid
        deltas.append((lo - rating) / 2)

    inc = -sum(deltas) / n - 1
    deltas = [d + inc for d in deltas]

    s = min(n, 4 * round(math.sqrt(n)))
    top = sorted(range(n), key=lambda i: -ratings[i])[:s]
    inc2 = min(max(-sum(deltas[i] for i in top) / s, -10.0), 0.0)
    deltas = [d + inc2 for d in deltas]

    return {participants[i][0]: int(round(deltas[i])) for i in range(n)}


class RatingError(Exception):
    pass


def apply_contest_ratings(contest):
    """Apply rating changes for a finished, rated contest. Idempotent and atomic."""
    from accounts.models import UserProfile
    from contests.models import Contest, ContestStanding
    from contests.scoring import recompute_standings
    from notifications.models import Notification
    from submissions.models import Verdict

    from .models import RatingHistory

    with transaction.atomic():
        contest = Contest.objects.select_for_update().get(pk=contest.pk)
        if contest.rating_applied:
            raise RatingError("Bu musobaqa uchun reyting allaqachon hisoblangan.")
        if not contest.is_rated:
            raise RatingError("Bu musobaqa reytingli emas.")
        if contest.end_time > timezone.now():
            raise RatingError("Musobaqa hali tugamagan.")
        if contest.submissions.filter(verdict__in=[Verdict.PENDING, Verdict.RUNNING]).exists():
            raise RatingError("Barcha yuborishlar tekshirilmaguncha reytingni hisoblab bo'lmaydi.")

        recompute_standings(contest)
        standings = list(
            ContestStanding.objects.filter(contest=contest, participant__is_virtual=False)
            .filter(participant__submissions__isnull=False)
            .distinct()
            .select_related("participant__user__profile")
        )
        # Re-rank among rated participants only.
        ordered = sorted(standings, key=lambda s: (-s.score, s.penalty))
        keys = [(-s.score, s.penalty) for s in ordered]
        entries = []
        for s in ordered:
            place = 1 + sum(1 for k in keys if k < (-s.score, s.penalty))
            entries.append((s.participant.user_id, s.participant.user.profile.rating, place, s))

        deltas = calculate_deltas([(uid, rating, place) for uid, rating, place, _ in entries])
        profiles = {p.user_id: p for p in UserProfile.objects.select_for_update().filter(user_id__in=deltas)}
        history, notes = [], []
        for uid, old, place, _ in entries:
            profile = profiles[uid]
            new = max(0, old + deltas[uid])
            profile.rating = new
            profile.max_rating = max(profile.max_rating, new)
            profile.rated_contests += 1
            history.append(RatingHistory(user_id=uid, contest=contest, rank=place, old_rating=old, new_rating=new))
            sign = "+" if new >= old else ""
            notes.append(Notification(
                user_id=uid, kind=Notification.KIND_RATING,
                title="Reytingingiz yangilandi",
                message=f"\"{contest.title}\" natijasida reytingingiz {old} -> {new} ({sign}{new - old}).",
                link=f"/contests/{contest.pk}/standings",
            ))
        UserProfile.objects.bulk_update(profiles.values(), ["rating", "max_rating", "rated_contests"])
        RatingHistory.objects.bulk_create(history)
        Notification.objects.bulk_create(notes)
        contest.rating_applied = True
        contest.save(update_fields=["rating_applied"])
        return len(history)
