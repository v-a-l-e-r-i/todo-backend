# Todo List API

A production-ready backend for a Todo List application, built with **FastAPI**,
**SQLAlchemy 2.0 (async)**, **PostgreSQL**, and **JWT authentication**. Users,
projects, and tasks are fully isolated per account.

## Tech stack

- Python 3.12, FastAPI, Pydantic v2
- SQLAlchemy 2.0 (async) + asyncpg, Alembic migrations
- JWT access/refresh tokens (python-jose) with server-side refresh-token
  revocation, bcrypt password hashing (passlib)
- PostgreSQL 16, Docker & Docker Compose
- Pytest + httpx (async) for API tests, run against an in-memory SQLite DB
- slowapi for rate limiting, a small Helmet-style security-headers middleware

## Project structure

```
app/
├── api/            # FastAPI routers (auth, users, projects, tasks)
├── core/           # config, db engine/session, JWT & password hashing, DI
├── models/         # SQLAlchemy ORM models
├── schemas/        # Pydantic request/response schemas
├── services/       # business logic, one class per domain
├── repositories/    # data-access layer (SQL queries only, no business rules)
├── utils/          # small shared helpers
├── middleware/      # security headers
├── exceptions/      # domain exceptions + global handlers
└── main.py         # app assembly: routers, middleware, CORS, rate limits
migrations/          # Alembic (async env.py + versions/)
tests/               # pytest suite (auth, projects, tasks)
seed.py              # creates a demo user with sample projects/tasks
```

## Quick start (Docker — recommended)

1. Copy the environment file and adjust `SECRET_KEY` at minimum:

   ```bash
   cp .env.example .env
   ```

2. Build and start everything (Postgres + API). The API container runs
   `alembic upgrade head` automatically before starting, so the schema is
   always up to date:

   ```bash
   docker compose up --build
   ```

3. The API is now available at `http://localhost:8000`.
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`
   - Health check: `http://localhost:8000/health`

4. (Optional) seed some demo data:

   ```bash
   docker compose exec api python seed.py
   ```

   This creates `demo@example.com` / `DemoPass123!` with two projects and a
   few tasks.

## Running locally without Docker

Requires a running PostgreSQL instance.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # point DATABASE_URL at your local Postgres
alembic upgrade head
uvicorn app.main:app --reload
```

## Running the tests

The test suite uses an in-memory SQLite database (via `aiosqlite`), so it
runs without any external services:

```bash
pip install -r requirements.txt
pytest -v
```

## Authentication flow

1. `POST /api/v1/auth/register` — create an account.
2. `POST /api/v1/auth/login` — returns an `access_token` (30 min default) and
   a `refresh_token` (7 days default).
3. Send `Authorization: Bearer <access_token>` on all protected endpoints.
4. `POST /api/v1/auth/refresh` — exchanges a valid refresh token for a new
   token pair. Refresh tokens are single-use (rotated); reusing one fails.
5. `POST /api/v1/auth/logout` — revokes a specific refresh token server-side.

## Key endpoints

| Method | Path                        | Description                          |
|--------|-----------------------------|---------------------------------------|
| POST   | /api/v1/auth/register       | Register                              |
| POST   | /api/v1/auth/login          | Login                                 |
| POST   | /api/v1/auth/refresh        | Refresh tokens                        |
| POST   | /api/v1/auth/logout         | Logout (revoke refresh token)         |
| GET    | /api/v1/auth/me             | Current user                          |
| GET/PATCH | /api/v1/users/me         | View/update own profile               |
| POST   | /api/v1/projects            | Create project                        |
| GET    | /api/v1/projects            | List own projects                     |
| GET/PATCH/DELETE | /api/v1/projects/{id}| Manage a single project                |
| POST   | /api/v1/tasks                | Create task (standalone or in project)|
| GET    | /api/v1/tasks                | List/filter/search/paginate tasks     |
| GET/PATCH/DELETE | /api/v1/tasks/{id}   | Manage a single task                   |
| PATCH  | /api/v1/tasks/{id}/status     | Change status (auto-sets completed_at)|
| PATCH  | /api/v1/tasks/{id}/move       | Move task to a different project      |

### Task filtering (`GET /api/v1/tasks`)

```
?status=TODO
?priority=HIGH
?project_id=<uuid>
?search=meeting
?overdue=true
?due_today=true
?completed=true
?page=1&size=20
?sort=-due_date        # prefix '-' for descending; fields: created_at,
                        # updated_at, due_date, priority, status, title
```

All list responses follow the paginated envelope:

```json
{
  "success": true,
  "message": "OK",
  "data": [ /* tasks */ ],
  "page": 1,
  "size": 20,
  "total": 42,
  "pages": 3
}
```

## Error format

All errors (validation, auth, not-found, conflicts, unhandled) are returned
in the same envelope:

```json
{
  "success": false,
  "message": "Human readable description",
  "errors": []
}
```

## Data isolation & authorization

Every project and task row has an `owner_id`. All queries are automatically
scoped to `current_user.id`, and any attempt to read/modify another user's
resource returns `403 Forbidden` (or `404` if the resource simply doesn't
exist). Endpoints without a valid access token return `401 Unauthorized`.

## Security notes

- Passwords are hashed with bcrypt; only the hash is stored.
- JWTs are signed with `HS256`; set a strong, random `SECRET_KEY` in
  production (see `.env.example`).
- Refresh tokens are tracked server-side by `jti` so a single token (or all
  of a user's tokens) can be revoked without needing a token blocklist cache.
- CORS is restricted to `CORS_ORIGINS` from the environment (no wildcard by
  default).
- A small middleware adds common security headers (`X-Frame-Options`,
  `X-Content-Type-Options`, `Strict-Transport-Security`, etc.).
- Rate limiting (`slowapi`) applies a default per-minute limit to all routes,
  configurable via `RATE_LIMIT_PER_MINUTE`.

## Database schema

```
User
├── Projects (1:N, cascade delete)
└── Tasks (1:N, cascade delete)

Project
└── Tasks (1:N, cascade delete) -- task.project_id is nullable (standalone tasks)
```

Indexes are defined on all foreign keys plus composite indexes on
`(owner_id, status)` and `(owner_id, due_date)` to keep the common filter/
sort queries fast.

## Notes on this environment

This code was generated and syntax-checked in a sandboxed environment
without network/package-registry access, so `pip install` and the test
suite could not be executed here. Everything has been checked with
`py_compile` for syntax correctness and reviewed for logical consistency,
but please run `pytest -v` yourself after `pip install -r requirements.txt`
before relying on it, and open an issue/fix anything that surfaces.
