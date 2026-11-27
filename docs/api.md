# REST API

Base path: `/api/`. Responses are JSON. Errors always have the form `{"detail": "...", "errors": {"field": ["..."]}}`, and the messages are in Uzbek. Lists are paginated as `{count, page, num_pages, page_size, results}`, with the `?page=` and `?page_size=` parameters (maximum 100). Authenticated requests send `Authorization: Bearer <access>`.

## Auth and users

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/register/` | `{username, email, password, password_confirm}` returns `{user, access, refresh}` |
| POST | `/auth/login/` | `{username (or email), password}` returns `{user, access, refresh}` |
| POST | `/auth/refresh/` | `{refresh}` returns `{access, refresh}` (refresh tokens rotate) |
| POST | `/auth/logout/` | `{refresh}` blacklists the token |
| GET, PATCH | `/auth/me/` | Current user; PATCH takes `email, full_name, bio, country, city, organization, show_submissions_publicly` |
| POST, DELETE | `/auth/me/avatar/` | Multipart `avatar`, 2 MB maximum |
| POST | `/auth/change-password/` | `{old_password, new_password, new_password_confirm}` |
| GET | `/users/{username}/` | Public profile with stats, rating history, contests and recent submissions |
| GET | `/users/search/?q=` | Username autocomplete |

## Problems

| Method | Path | Notes |
|---|---|---|
| GET | `/problems/` | Filters: `q`, `level` (`easy`/`medium`/`hard`), `difficulty_min`, `difficulty_max`, `tags=slug1,slug2`, `status` (`solved`/`attempted`/`unsolved`, requires auth), `ordering` (`code`, `-code`, `difficulty`, `-difficulty`, `popularity`, `newest`) |
| GET | `/problems/{code}/` | Statement and sample tests only |
| GET | `/tags/` | Tags with the number of visible problems |

## Submissions and runs

| Method | Path | Notes |
|---|---|---|
| POST | `/submissions/` | `{problem, language: python\|cpp, source_code, contest?}`; rate limited |
| GET | `/submissions/` | Filters: `problem`, `user`, `language`, `verdict`, `contest`, `mine=1` |
| GET | `/submissions/{id}/` | Includes `source_code` and `compile_output` only for permitted viewers, and per-test `results` |
| POST | `/runs/` | `{language, source_code, input_data, problem?}` custom run; rate limited |
| GET | `/runs/{id}/` | Owner only: `status, stdout, stderr, compile_output, exit_code, time_ms, memory_kb` |

## Contests

| Method | Path | Notes |
|---|---|---|
| GET | `/contests/?status=upcoming\|running\|finished` | |
| GET | `/contests/{id}/` | Includes `problems` once the contest has started (always for staff), the caller's `participation`, and `server_time` |
| POST, PATCH, DELETE | `/contests/`, `/contests/{id}/` | Staff only; `problems: [{problem, label, points}]` |
| POST | `/contests/{id}/join/`, `/leave/`, `/virtual/` | Registration, leaving (only before the start), virtual start |
| GET | `/contests/{id}/standings/?virtual=1` | Computed on the server |
| GET | `/contests/{id}/problems/{label}/` | Problem statement inside the contest |
| POST | `/contests/{id}/apply-ratings/` | Admin only |

## Other

`GET /rankings/?q=&rated=1`, `GET /stats/home/`, `GET /health/`, `GET /announcements/?contest=&global=1`, `GET /notifications/`, `GET /notifications/unread-count/`, `POST /notifications/{id}/read/`, `POST /notifications/read-all/`.

## Internal judge API

These endpoints require the `X-Judge-Token` header. Nginx blocks them for outside traffic.

| Method | Path | Notes |
|---|---|---|
| POST | `/internal/judge/claim/` | `{kind, id}` claims a specific job; `{}` claims the oldest pending or stale job. Returns 200 with the job, or 204 if there is nothing to claim |
| POST | `/internal/judge/result/` | Verdict and per-test results; 409 if the job is not RUNNING |
| POST | `/internal/judge/requeue/` | Puts a RUNNING job back to PENDING |
