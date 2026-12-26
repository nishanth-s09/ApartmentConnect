# ApartmentConnect

A calm, architectural, database-backed apartment management web application with procedural 3D campus views, three strictly separated role dashboards (`Management`, `Resident`, `Security`), immutable financial architecture, and phased delivery.

> **Current Stage:** Phase 1A Foundation — Design system, PostgreSQL schema & Alembic migration, demo seed script, authentication & CSRF/session security, lazy-loaded procedural 3D homepage, and all three dashboard shells.  
> **Planning Docs:** See [`docs/`](docs/) (16 approved blueprint documents — kept unmodified).

---

## Verified Local Runtime Versions
- **Node.js:** `26.15.1` (`npm 11.21.3`)
- **Python:** `3.14.6`
- **PostgreSQL:** `18.7`
- **Git:** `2.55.0.windows.3`

---

## Quick Setup (Windows PowerShell)

### 1. Create Environment Variables
Copy `.env.example` to `.env` and fill in your **local** values (never commit `.env` or share secrets in chat):
```powershell
Copy-Item .env.example .env
```

Generate a random `SECRET_KEY`:
```powershell
backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

### 2. Create PostgreSQL Databases
Using `psql` (or pgAdmin), create both databases:
```sql
CREATE DATABASE apartment_connect;
CREATE DATABASE apartment_connect_test;
```

### 3. Windows Application Control Note for `psycopg`
On Windows systems where Application Control blocks the prebuilt `psycopg_binary` wheel DLL, tell `psycopg` to use PostgreSQL 18's signed system `libpq.dll`:
```powershell
$env:PATH = "C:\Program Files\PostgreSQL\18\bin;$env:PATH"
$env:PSYCOPG_IMPL = "python"
```

### 4. Run Database Migrations
```powershell
cd backend
$env:FLASK_APP = "wsgi:app"
$env:RUN_SCHEDULER = "false"
.\.venv\Scripts\flask.exe db upgrade
```

### 5. Bootstrap First Management Account (or Seed Demo Data)
**Real first Management account (interactive CLI):**
```powershell
.\.venv\Scripts\flask.exe create-management
```

**Optional fictional Demo Data (*Green Meadows Residency*, clearly marked `Demo data`):**
Set `DEMO_MANAGEMENT_PASSWORD`, `DEMO_SECURITY_PASSWORD`, and `DEMO_RESIDENT_PASSWORD` in `.env` first, then run:
```powershell
.\.venv\Scripts\flask.exe seed-demo
```

### 6. Start Backend & Frontend
Terminal 1 (Backend on `http://127.0.0.1:5000`):
```powershell
cd backend
$env:PATH = "C:\Program Files\PostgreSQL\18\bin;$env:PATH"
$env:PSYCOPG_IMPL = "python"
$env:FLASK_APP = "wsgi:app"
.\.venv\Scripts\flask.exe run --port 5000
```

Terminal 2 (Frontend on `http://localhost:5173`, proxies `/api` to Flask):
```powershell
cd frontend
npm run dev
```

---

## Testing

### Backend (`pytest`)
```powershell
cd backend
$env:PATH = "C:\Program Files\PostgreSQL\18\bin;$env:PATH"
$env:PSYCOPG_IMPL = "python"
.\.venv\Scripts\pytest.exe
```

### Frontend Typecheck & Production Build
```powershell
cd frontend
npm run typecheck
npm run build
```

---

## Deployment & Backup Notes
See [`docs/deployment-plan.md`](docs/deployment-plan.md) for the single-origin Render deployment setup, environment variables, daily PostgreSQL backups (`pg_dump --format=custom`), private file storage backups, and data-retention notes.
