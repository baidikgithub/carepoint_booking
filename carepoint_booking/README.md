# CarePoint — Service Booking Full-Stack Application

React + FastAPI appointment-booking application for a clinic/service center.

## Features
- Customer registration (with password strength rules) and JWT login; session expiry is handled automatically.
- Browse future available slots, grouped by day and filterable by service.
- Book with an optional note, reschedule by picking from available slots, and cancel.
- Cancelled slots become bookable again; customers can't double-book overlapping times.
- Booking history with Upcoming / Past / Cancelled filters.
- Admin dashboard: create slots, deactivate/re-activate slots, view and cancel any booking, filter by status.
- PostgreSQL schema managed by Alembic migrations, with database-level integrity checks.
- API tests (pytest) covering auth, permissions, and the full booking lifecycle.

## Requirements
Python 3.10+, Node.js 18+, Docker Desktop.

## 0. Configuration (`.env`)
All configuration and secrets live in **one file at the project root: `.env`**.
It is read by docker compose, the backend (`backend/app/config.py`, Alembic) and the frontend (Vite).
`.env` is git-ignored; `.env.example` documents every variable.

```powershell
Copy-Item .env.example .env   # then edit .env
```

At minimum set `POSTGRES_PASSWORD`, `JWT_SECRET` (32+ characters), `ADMIN_EMAIL` / `ADMIN_PASSWORD`,
and `SERVICES` (the clinic's services, comma-separated; admins pick from this list when creating slots,
and the API rejects anything else). Restart the backend after editing `SERVICES`. Generate a secret with:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Only `VITE_*` variables are exposed to the browser. Never put secrets in them.

> The PostgreSQL password is only applied when the database volume is first created.
> To change it later, run `docker compose down -v` (this **deletes all data**) and start again.

## 1. Start PostgreSQL
From the project root:
```powershell
docker compose up -d
```

## 2. Start the backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
API docs: http://localhost:8000/docs (use the **Authorize** button to sign in).
On startup the admin account from `ADMIN_EMAIL` / `ADMIN_PASSWORD` is created if it does not exist.
Changing those values later does not change an existing account.

> These commands call the venv's `python.exe` directly, so they work even where PowerShell
> script execution (`activate`) is disabled. On macOS/Linux use `.venv/bin/python` instead.

## 3. Start the frontend
In a second terminal:
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open http://localhost:5173 (or the `FRONTEND_PORT` you set; keep `CORS_ORIGINS` in sync).

`package.json` overrides Rollup and esbuild with their WebAssembly builds so the frontend runs on
machines whose application-control policy blocks native Node add-ons.

## 4. Tests
From `backend`:
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
Tests use a temporary SQLite database and their own settings; they never touch `.env` data.

## API summary
| Method | Path | Who |
|---|---|---|
| POST | `/api/auth/register` | public |
| POST | `/api/auth/login` (JSON) · `/api/auth/token` (OAuth2 form) | public |
| GET | `/api/auth/me` | signed in |
| GET | `/api/services` | public |
| GET | `/api/slots?service=` | public |
| POST | `/api/bookings` | signed in |
| GET | `/api/bookings/mine?status=` | signed in |
| PATCH | `/api/bookings/{id}/reschedule` | owner or admin |
| PATCH | `/api/bookings/{id}/cancel` | owner or admin |
| POST / GET | `/api/admin/slots` (`?upcoming_only=true`) | admin |
| DELETE | `/api/admin/slots/{id}` (deactivate) | admin |
| PATCH | `/api/admin/slots/{id}/activate` | admin |
| GET | `/api/admin/bookings?status=` | admin |
| GET | `/api/health` (includes DB check) | public |

## Database
`users`, `slots`, `bookings`. A partial unique index (`slot_id WHERE status = 'confirmed'`) prevents
double booking while still allowing a slot to be re-booked after a cancellation. Check constraints
enforce valid roles, booking statuses, and `ends_at > starts_at`.

## Production hardening
This is a local prototype. Before production: HTTPS, a secrets manager instead of `.env`,
email verification and password reset, rate limiting on login, audit logging, and a
timezone/business-hours policy.
