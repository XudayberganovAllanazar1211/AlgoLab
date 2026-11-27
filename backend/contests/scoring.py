"""Codeforces-style contest scoring, computed entirely on the server.

For a problem worth ``x`` points that is accepted ``t`` whole minutes after
the participant's start, after ``k`` rejected attempts:

    score = max(round(0.3 * x), x - floor(x * t / 250) - 50 * k)

Rejected attempts are WA, TLE, MLE and RE. Compilation errors and system
errors are not penalised. Submissions after the first accepted one on a
problem are ignored. Participants are ordered by total score (descending),
then by penalty (sum of acceptance minutes, ascending).

Virtual participants are scored the same way relative to their own start
time. Their rank is the place they would have taken among the official
participants; official ranks are never affected by virtual participants.
"""
from django.db import transaction

from submissions.models import PENALTY_VERDICTS, Submission, Verdict

from .models import Contest, ContestParticipant, ContestStanding


def problem_score(points, minutes, wrong_attempts):
    return max(round(0.3 * points), points - (points * minutes) // 250 - 50 * wrong_attempts)


def compute_row(participant, contest_problems, submissions):
    """Compute the standing for one participant from their submissions (oldest first)."""
    by_problem = {cp.problem_id: cp for cp in contest_problems}
    results = {cp.label: {"points": 0, "attempts": 0, "accepted": False, "minute": None, "pending": 0} for cp in contest_problems}
    start, end = participant.start_time, participant.end_time

    for sub in submissions:
        cp = by_problem.get(sub.problem_id)
        if cp is None or not (start <= sub.created_at < end):
            continue
        cell = results[cp.label]
        if cell["accepted"]:
            continue
        if sub.verdict in (Verdict.PENDING, Verdict.RUNNING):
            cell["pending"] += 1
        elif sub.verdict == Verdict.AC:
            minute = int((sub.created_at - start).total_seconds() // 60)
            cell.update(accepted=True, minute=minute, points=problem_score(cp.points, minute, cell["attempts"]))
        elif sub.verdict in PENALTY_VERDICTS:
            cell["attempts"] += 1

    score = sum(c["points"] for c in results.values())
    penalty = sum(c["minute"] for c in results.values() if c["accepted"])
    solved = sum(1 for c in results.values() if c["accepted"])
    return score, penalty, solved, results


@transaction.atomic
def recompute_standings(contest: Contest):
    contest_problems = list(contest.contest_problems.all())
    participants = list(contest.participants.select_related("contest"))
    subs_by_participant = {}
    for sub in Submission.objects.filter(contest=contest, participant__isnull=False).order_by("created_at", "id"):
        subs_by_participant.setdefault(sub.participant_id, []).append(sub)

    rows = []
    for p in participants:
        score, penalty, solved, results = compute_row(p, contest_problems, subs_by_participant.get(p.id, []))
        rows.append((p, score, penalty, solved, results))

    official = sorted((r for r in rows if not r[0].is_virtual), key=lambda r: (-r[1], r[2]))
    keys = [(-r[1], r[2]) for r in official]

    def official_rank(key):
        # Standard competition ranking: equal keys share the same rank.
        return 1 + sum(1 for k in keys if k < key)

    existing = {s.participant_id: s for s in ContestStanding.objects.filter(contest=contest)}
    to_create, to_update = [], []
    for p, score, penalty, solved, results in rows:
        rank = official_rank((-score, penalty))
        standing = existing.get(p.id)
        if standing is None:
            to_create.append(ContestStanding(participant=p, contest=contest, score=score, penalty=penalty,
                                             solved=solved, rank=rank, problem_results=results))
        else:
            standing.score, standing.penalty, standing.solved = score, penalty, solved
            standing.rank, standing.problem_results = rank, results
            to_update.append(standing)
    ContestStanding.objects.bulk_create(to_create)
    ContestStanding.objects.bulk_update(to_update, ["score", "penalty", "solved", "rank", "problem_results"])


def participant_for_submission(user, contest, moment):
    """Return the participant record that should own a submission made now, or None."""
    for p in ContestParticipant.objects.filter(contest=contest, user=user).select_related("contest"):
        if p.is_active(moment):
            return p
    return None
