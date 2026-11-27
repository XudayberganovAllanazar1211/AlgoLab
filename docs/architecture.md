# Architecture

```
            ┌──────────── frontend (Nginx) :8080 ────────────┐
 browser ──►│ /           React SPA (static build)           │
            │ /api, /admin ──► backend:8000 (gunicorn)       │
            │ /static, /media  shared volumes                │
            │ /api/internal/  → 404 (never exposed)          │
            └────────────────────────────────────────────────┘
 backend (Django + DRF) ──► PostgreSQL
            │  RPUSH job refs                  ▲ claim / result (X-Judge-Token)
            ▼                                  │
          Redis ──── BLPOP ────► judge worker ─┘ ──docker.sock──► sandbox containers (one per job)
```

## Backend apps

| App | Responsibility | Models |
|---|---|---|
| `accounts` | Registration, JWT login, profile, avatar, password change, public profiles | `User` (case-insensitive unique username and email), `UserProfile` |
| `problems` | Problemset, visibility rules, admin test upload, sample data | `Problem`, `Tag`, `ProblemTag`, `TestCase` |
| `submissions` | Submissions, custom runs, privacy rules, Redis queue producer, internal judge API | `Submission`, `SubmissionResult`, `CustomRun` |
| `contests` | Contests, registration, virtual participation, server-side scoring | `Contest`, `ContestProblem`, `ContestParticipant`, `ContestStanding` |
| `rankings` | Rating algorithm, leaderboard, `apply_ratings` command | `RatingHistory` |
| `notifications` | Per-user notifications and announcements | `Notification`, `Announcement` |
| `core` | Pagination, Uzbek error handler, homepage stats, health check | |

## Key rules

- **Problem visibility:** a problem is visible if `is_public` is set, or if it belonged to a contest that has finished. Hidden problems are reachable only through `/api/contests/{id}/problems/{label}/` once the contest has started.
- **Contest scoring** (`contests/scoring.py`): `max(0.3x, x − ⌊x·t/250⌋ − 50k)`. WA, TLE, MLE and RE count as wrong attempts; CE and SE do not. Ties are broken by penalty, the sum of acceptance minutes. Standings are recomputed on the server after every judged contest submission. Client-side timers are never trusted: every submission is checked against the participant's window using server time.
- **Virtual participation:** available only for finished contests. The participant gets their own start time. Virtual participants are ranked as if they had competed, but they never affect official ranks or ratings.
- **Rating** (`rankings/rating.py`): an Elo-based seed and geometric-mean method modelled on Codeforces, with zero-sum and top-player corrections. It is applied once per contest, inside a transaction, and only to official participants who submitted at least once. It refuses to run while submissions are still pending. Rating calculation is separate from contest scoring.
- **Submission privacy** (`submissions/visibility.py`): submissions from contest participations still in progress are hidden from everyone except the owner and staff. Users can hide all their submissions. Another user's source code is visible only to people who have solved that problem.

## Frontend

`src/pages` contains one component per route. `src/components/ui.jsx` holds the design system (buttons, cards, tables, modals, dropdowns, form fields, loading, empty and error states, pagination, tabs). Toasts come from `src/context/ToastContext.jsx`. Auth state is in `src/context/AuthContext.jsx`: JWTs are kept in localStorage and refreshed automatically on a 401. The Monaco editor is bundled locally with only the Python and C++ grammars (`src/lib/monaco-core.js`) and lazy-loaded on problem pages. Editor drafts are saved per problem and language. All UI text is in Uzbek (Latin script).
