# AlgoLab

AlgoLab is a competitive programming platform with an Uzbek-language interface. Users solve original problems in Python 3 or C++17, get verdicts from a self-hosted Docker judge, take part in Codeforces-style contests and earn an Elo-based rating.

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS 4, React Router, Monaco Editor, Axios |
| Backend | Django 5.2 LTS, Django REST Framework, Simple JWT, PostgreSQL |
| Queue / cache | Redis |
| Judge | Separate Python worker that runs every job in a disposable Docker container |
| Deployment | Docker Compose, Nginx |

## Repository layout

```
backend/          Django project (algolab/) and apps:
                  accounts, problems, submissions, contests, rankings, notifications, core
judge/            Independent judge worker (algolab_judge/), worker image, sandbox image, tests
frontend/         React SPA (src/pages, src/components, src/lib)
infrastructure/   docker-compose.yml, nginx/default.conf
docs/             PROJECT_STATUS.md, architecture.md, judge.md, api.md
compose.yaml      Includes infrastructure/docker-compose.yml so `docker compose up` works from the root
.env.example      All configuration variables
```

## Quick start with Docker (recommended)

Prerequisites: Docker Engine 24 or newer with Compose v2.20 or newer, on a Linux host. Docker Desktop works for development.

```bash
cp .env.example .env
# Edit .env: set DJANGO_SECRET_KEY, POSTGRES_PASSWORD and JUDGE_API_TOKEN to long random values
docker compose up --build -d
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py seed_demo          # sample problems, contests, demo users
# wait until the judge has processed the seeded submissions (docker compose logs -f judge), then:
docker compose exec backend python manage.py apply_ratings
```

Open http://localhost:8080. The admin panel is at http://localhost:8080/admin/.

`seed_demo` prints the password of the demo accounts (`aziza`, `bekzod`, `dilshod`, `malika`, `sardor`, `nodira`). You can choose it with `--demo-password`. Use `--problems-only` to load only the problemset.

Migrations run automatically when the backend container starts (`RUN_MIGRATIONS=1`). To run them by hand: `docker compose exec backend python manage.py migrate`.

## Local development without Docker

You need Python 3.12 or newer and Node 20 or newer. PostgreSQL and Redis are optional: without `POSTGRES_DB` the backend uses SQLite, and without `REDIS_URL` the judge polls the backend for work.

```bash
python -m venv .venv
.venv/bin/pip install -r backend/requirements.txt -r judge/requirements.txt
cd backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py createsuperuser
../.venv/bin/python manage.py seed_demo
JUDGE_API_TOKEN=dev-token ../.venv/bin/python manage.py runserver      # http://127.0.0.1:8000

cd ../frontend
npm install
npm run dev                                                           # http://localhost:5173, proxies /api and /admin
```

Start the judge worker in a third terminal.

**With Docker (safe):**

```bash
docker build -t algolab-sandbox:latest -f judge/sandbox/Dockerfile judge
cd judge
JUDGE_API_TOKEN=dev-token JUDGE_API_URL=http://127.0.0.1:8000/api/internal/judge python -m algolab_judge
```

**Without Docker (unsafe, for trusted code only):**

```bash
cd judge
pip install ziglang          # provides a C++ compiler on machines without g++
ALLOW_UNSAFE_LOCAL_EXECUTION=1 JUDGE_SANDBOX=local JUDGE_API_TOKEN=dev-token \
  JUDGE_API_URL=http://127.0.0.1:8000/api/internal/judge python -m algolab_judge
```

The local sandbox runs code directly on your machine with only time and memory limits. It exists to develop the judging pipeline. Never expose it to other users.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | none (required when `DJANGO_DEBUG=0`) | Django cryptographic key |
| `DJANGO_DEBUG` | `1` outside Docker, `0` in Compose | Debug mode |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1],backend` | Comma-separated host names. Keep `backend`, the judge uses it |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | empty | Origins allowed to post to the admin panel, e.g. `https://algolab.uz` |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | Only needed when the SPA is served from another origin |
| `DJANGO_SECURE_COOKIES` | `1` when not in debug | Set to `0` when serving over plain HTTP |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | none | PostgreSQL. SQLite is used if `POSTGRES_DB` is unset |
| `REDIS_URL` | empty | Redis for the judge queue and cache |
| `JUDGE_API_TOKEN` | empty, which disables the internal API | Shared secret between backend and judge |
| `JUDGE_STALE_SECONDS` | `300` | A job stuck in RUNNING this long becomes claimable again |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | `30`, `14` | Token lifetimes |
| `THROTTLE_SUBMIT`, `THROTTLE_RUN`, `THROTTLE_AUTH` | `12/min`, `20/min`, `20/min` | Rate limits |
| Judge: `JUDGE_API_URL`, `JUDGE_SANDBOX` (`docker` or `local`), `JUDGE_SANDBOX_IMAGE`, `JUDGE_CONCURRENCY`, `JUDGE_DOCKER_RUNTIME`, `JUDGE_POLL_INTERVAL`, `ALLOW_UNSAFE_LOCAL_EXECUTION` | see `judge/algolab_judge/worker.py` | Worker configuration |

## Adding problems and test cases

1. Open **Admin panel → Masalalar → Masala qo'shish** (Problems → Add). The next free code, such as `AL019`, is filled in for you.
2. Fill in the statement, input and output descriptions, constraints and the explanation. Statements support paragraphs, `- ` lists, `` `code` `` and `$math$` with a small LaTeX subset (`\le`, `^{}`, `_{}`, `\cdot`, and others).
3. Set the time limit, memory limit and checker:
   - `tokens`: whitespace-insensitive comparison (the default)
   - `lines`: compares line by line, ignoring trailing spaces
   - `float`: absolute or relative error up to 1e-6
4. Add tests in the inline editor. You can paste the text or upload `.in`/`.out` files. Tick **namuna** (sample) for tests that should appear in the statement. All other tests stay hidden.
5. For many tests, use **Testlarni ZIP orqali yuklash** (upload tests as ZIP) on the problem page. The archive should contain `1.in`/`1.out`, `2.in`/`2.ans`, and so on. You can mark the first N tests as samples and choose whether to replace the existing tests.
6. Untick **ommaviy** (public) to keep a problem out of the public problemset. Problems used in a contest become visible automatically once that contest has ended.

Contests can be created in the admin panel, or on the site by staff users (**Musobaqa yaratish**, "create contest"). Admin actions: rejudge submissions, recompute standings, apply ratings, and send an announcement to contest participants.

## Running tests

```bash
cd backend && ../.venv/bin/python manage.py test          # 97 tests: models, API, auth, permissions, throttling, scoring, rating, admin
cd judge   && python -m unittest discover -s tests -v       # 34 tests: verdicts, sandbox flags, checker, worker
cd frontend && npm test && npm run build                    # 10 tests: routes, forms, renderer, formatting
```

By default the judge tests use the local sandbox. Set `JUDGE_TEST_SANDBOX=docker` to run the same tests against real containers after building `algolab-sandbox:latest`.

## Production deployment

- Run on a Linux host. Put a TLS-terminating proxy in front of the `frontend` service, or add certificates to `infrastructure/nginx/default.conf`. Then set `DJANGO_SECURE_COOKIES=1`, `DJANGO_SSL_REDIRECT=1`, `DJANGO_HSTS_SECONDS=31536000` and `DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain`.
- Use long random values for `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD` and `JUDGE_API_TOKEN`. Never commit `.env`.
- To scale judging, raise `JUDGE_CONCURRENCY`, or run more `judge` replicas. They can be on other hosts if they can reach the backend and Redis. Claiming is atomic, so a job is never judged twice at the same time.
- Ideally, run the judge on a dedicated machine with a hardened runtime such as gVisor (`JUDGE_DOCKER_RUNTIME=runsc`). See [docs/judge.md](docs/judge.md).
- Back up the `pgdata` volume. Media uploads (avatars) live in the `media` volume.

## Security considerations

- User code never runs inside Django or on the host. Each job runs in a fresh container with no network, a read-only root filesystem, a non-root user, all capabilities dropped, `no-new-privileges`, memory, CPU and process limits, small tmpfs mounts and automatic removal. [docs/judge.md](docs/judge.md) has the full list and the threat model.
- Only the judge worker can reach the Docker socket. The worker publishes no ports. Access to the socket is equivalent to root on that host, so treat the worker host as security-critical.
- Hidden tests are only returned by `/api/internal/judge/*`. That API is protected by `JUDGE_API_TOKEN` (compared in constant time), disabled when no token is set, and blocked by Nginx for outside traffic. Public endpoints only serialize tests marked as samples. Per-test results contain only the verdict, time and memory.
- Passwords are hashed with Django's PBKDF2 and checked by its password validators. JWT refresh tokens rotate and are blacklisted on logout.
- Submissions, code runs and authentication are rate limited.
- Statements are rendered without `innerHTML`, so problem text cannot inject scripts.
- Ratings change only through `apply_contest_ratings`. That runs once per contest inside a transaction, and the rating fields are read-only in the API and admin panel.

## Known limitations

- The Docker sandbox, PostgreSQL, Redis and Nginx have not been run in the environment where this project was built, because Docker was unavailable there. Everything was tested with SQLite, the local sandbox, and C++ compiled with Zig's clang. See [docs/judge.md](docs/judge.md#verification-status).
- Time and memory figures come from the supervisor inside the sandbox (`rusage`). A program that deliberately attacks its own supervisor can only spoil its own verdict. The hard wall-clock timeout is enforced from outside the container.
- Checking is either exact or token based. Special judges (custom checkers) are not implemented yet.
- Live updates use polling (every 1–2 seconds while a verdict is pending, every 15 seconds for running standings), not WebSockets.
- No interactive debugger is included. The custom-run panel (stdin, stdout, stderr, time, memory, exit code) is the debugging tool.
