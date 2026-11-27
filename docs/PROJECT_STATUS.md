# AlgoLab — project status

Last audit: 27 November 2026.

## Verification summary

| Check | Result |
|---|---|
| Backend tests (`manage.py test`) | **97 passed** |
| `manage.py check`, `makemigrations --check` | No issues, no missing migrations |
| `manage.py check --deploy` (with the HTTPS variables set) | Only W021 (HSTS preload), which is optional |
| Judge tests (local sandbox, real Python and C++ programs) | **34 passed** |
| Frontend tests (Vitest) | **10 passed** |
| Frontend production build (`vite build`) | Succeeds |
| Manual browser walkthrough (earlier session) | Register/login, problemset, Monaco editor, custom run, submit → AC 10/10, contest standings, profile, rating chart, light/dark theme, phone width |
| Docker / Docker Compose / PostgreSQL / Redis / Nginx | **Never run.** Docker is not installed on the build machine |

## Fully implemented and tested

- **Accounts:** registration, login with username or email, JWT access/refresh with rotation and a blacklist on logout, profile editing, avatar upload, password change, public profiles with statistics. Usernames and emails are unique regardless of case.
- **Problemset:** search, level and difficulty-range filters, tag filters, solved/attempted/unsolved status, sorting by ID, difficulty, popularity and newest, pagination, acceptance rate, per-user status.
- **Problem visibility:** public problems; hidden contest problems open automatically after their contest ends. Hidden tests are never returned by public endpoints (covered by tests).
- **Submissions:** creation with validation, a 64 KB source limit, rate limiting, a Redis queue with a database fallback, verdicts, per-test results without test data, filters, privacy rules and source-code visibility rules.
- **Custom runs:** stdin, stdout, stderr, time, memory and exit code. They never create submissions.
- **Judge pipeline:** atomic claiming, stale-job recovery, a token-protected internal API, compile → run → compare → aggregate, and all nine verdicts. Tested with the local sandbox.
- **Contests:** create/edit (staff, via API and UI), registration and leaving, countdowns using server time, Codeforces-style server-side scoring, live standings, virtual participation, rejecting submissions before the start and after the end.
- **Ratings:** Elo-based Codeforces-style algorithm, applied once per contest inside a transaction, rating history, leaderboard, rank titles.
- **Admin panel (Uzbek):** problems with inline test editing and file upload, bulk ZIP test upload, tags, contests with problems, rejudge action, rating and standings actions, announcements with participant notifications.
- **Notifications and announcements:** API and UI, including the unread badge.
- **Frontend:** every page is in Uzbek, uses a shared component system, works in light and dark themes, and is responsive. The Monaco editor supports Python and C++ with autocompletion, font size, reset, Ctrl+Enter / Ctrl+Shift+Enter shortcuts, and drafts saved per problem.
- **Sample content:** 18 original problems (15 public) with hidden tests generated from reference solutions, 3 contests and 6 demo users.

## Partially implemented (code exists, not verified end to end)

- **Docker sandbox** (`judge/algolab_judge/sandbox.py`, `judge/sandbox/Dockerfile`). Tests check the hardening flags and cleanup through a mocked `docker` CLI. The real container run, the Linux branch of `runner.py` (rlimits and `wait4`) and fork-bomb containment through `--pids-limit` have never been executed.
- **Docker Compose stack** (`infrastructure/docker-compose.yml`, the Dockerfiles, `infrastructure/nginx/default.conf`). Written but never built or started.
- **PostgreSQL and Redis.** The code paths are standard (Django's PostgreSQL backend, `redis-py`), but every test so far ran on SQLite with a mocked Redis.

## Missing or optional (not started)

- Custom checkers (special judges) for problems with several correct answers.
- WebSocket push updates (polling is used instead).
- Interactive debugger; the custom-run panel serves that purpose.
- Email verification and password reset by email (no mail backend is configured).
- Re-entering the password when changing the account email.
- A frontend UI for problem authoring (it is done in the Django admin panel).

## Fixed in this audit

1. **Login and registration were not rate limited.** `throttle_scope` was set, but no throttle class was active, so password guessing was unlimited. Fixed in `backend/accounts/views.py`; regression tests are in `backend/core/tests/test_errors.py`.
2. **The Nginx block for the internal judge API did not work.** A plain `location /api/internal/` loses to the regex `location ~ ^/(api|admin)/`, so the API would have been proxied publicly (it was still token-protected). Changed to `location ^~ /api/internal/`.
3. **Some API errors came back in English or as raw Python reprs**: invalid tokens, 405, malformed JSON and 429. `backend/core/exceptions.py` now always returns Uzbek, and the throttle message includes the wait time. Covered by tests.
4. **The runner could abort every run on Linux** if it requested an rlimit above the container's hard limit (all runs would end as System Error). `runner.py` now caps each limit at the current hard limit.
5. **Test isolation:** `APITest` now clears the cache before each test, so throttle counters don't leak between tests.

## Known issues and limitations

- **Time and memory are measured inside the sandbox** (rusage from the supervisor). A malicious program can only spoil its own verdict, and the hard wall-clock timeout is enforced outside the container.
- **Docker socket access equals root on the judge host.** Use a dedicated host, ideally with gVisor (`JUDGE_DOCKER_RUNTIME=runsc`).
- **`DJANGO_DEBUG` defaults to `1` when the variable is unset**, for local convenience. Compose sets it to `0`. Production must not rely on the default.
- **Standings are recomputed in full** after every contest submission and verdict. That's fine for small contests; very large ones would need incremental updates or a background job.
- **Information about running contests:**
  - Problemset solved counts for *public* problems include submissions from a running contest.
  - Contest problem pages show solved counts during the contest (Codeforces does the same).
- **Request size limits:** `DATA_UPLOAD_MAX_MEMORY_SIZE` is 64 MB, to allow large tests pasted into the admin panel. API JSON bodies are capped by the same value; per-field validators cap source code at 64 KB and run input at 1 MB.
- **Token storage:** JWTs are kept in `localStorage`. Statements are rendered without `innerHTML`, but any future XSS bug would expose those tokens.
- **Local development mode** (`JUDGE_SANDBOX=local`) runs code **without isolation**. It is only for trusted test code on a developer machine.
- **Dev servers:** the local backend, frontend and judge worker from the previous session are no longer running. Restart them with the commands below.

## Commands to continue

Local development (Windows paths shown; on Linux/macOS use `.venv/bin/python`):

```powershell
.venv\Scripts\python.exe backend\manage.py migrate
```
```powershell
$env:JUDGE_API_TOKEN="local-dev-judge-token"; .venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```
```powershell
npm --prefix frontend run dev
```
```powershell
cd judge; $env:JUDGE_SANDBOX="local"; $env:ALLOW_UNSAFE_LOCAL_EXECUTION="1"; $env:JUDGE_API_TOKEN="local-dev-judge-token"; $env:JUDGE_API_URL="http://127.0.0.1:8000/api/internal/judge"; ..\.venv\Scripts\python.exe -m algolab_judge
```

Tests and build:

```powershell
cd backend; ..\.venv\Scripts\python.exe manage.py test
```
```powershell
cd judge; ..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
```powershell
cd frontend; npm test; npm run build
```

Next steps on a machine with Docker:

1. Build the sandbox image and run the judge tests against real containers:
   ```bash
   docker build -t algolab-sandbox:latest -f judge/sandbox/Dockerfile judge
   cd judge && JUDGE_TEST_SANDBOX=docker python -m unittest discover -s tests -v
   ```
2. Check that a fork bomb, a network call and a write outside `/box` are blocked. For example, submit `import os; [os.fork() for _ in range(200)]`, which should get RE or TLE while the host stays healthy.
3. Start the full stack:
   ```bash
   cp .env.example .env   # set the three secrets
   docker compose up --build -d
   docker compose exec backend python manage.py createsuperuser
   docker compose exec backend python manage.py seed_demo
   docker compose exec backend python manage.py apply_ratings   # after the judge has processed the queue
   ```
4. Confirm that `curl -i http://localhost:8080/api/internal/judge/claim/` returns 404 from Nginx.
5. Run the backend tests against PostgreSQL: set the `POSTGRES_*` variables and run `python manage.py test`.
