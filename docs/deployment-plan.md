# ApartmentConnect — Deployment Plan (Render-Compatible)

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Target Platform:** **Render** — beginner-friendly, same-site **single Web Service** serving the built React SPA + Flask API (`/api/v1/*`) + managed **Render PostgreSQL**. Zero CORS configuration, true same-site `HttpOnly` + `Secure` + `SameSite=Lax` cookies.

---

## 1. Production Topology on Render

```mermaid
flowchart LR
    User["Users (HTTPS)"] --> Render["Render Web Service\n(Gunicorn + Flask)\nServes /api/v1/* & frontend/dist/*"]
    Render --> PG["Render PostgreSQL\n(Managed DB + Auto Backups)"]
    Render --> Disk["Private Persistent Disk\n(/var/data/uploads)\n(Optional upgrade: R2/S3)"]
    Render --> RZP["Razorpay Test Mode"]
    Render --> Mail["SMTP / Resend Email"]
    Render --> LLM["Configured LLM API"]
```

- **Why a single Web Service?**
  - Beginner-friendly (one URL, one deploy pipeline via `render.yaml`).
  - Guaranteed **same-site** origin for session cookies & CSRF protection.
  - Lower starter cost than splitting static CDN + API + proxy rules.
- **Gunicorn Configuration:**
  - Initially `1 worker + 4 threads` (`--workers 1 --threads 4 --timeout 60`) with `RUN_SCHEDULER=true` so APScheduler runs cleanly inside a single process guarded by PostgreSQL advisory locks.
  - When scaling past 1 worker or instance later, set `RUN_SCHEDULER=false` on web instances and promote scheduled commands (`flask run-job ...`) to Render Cron Jobs.

---

## 2. Build & Start Commands (`render.yaml`)

- **Build Command:**
  ```bash
  cd frontend && npm ci && npm run build && cd ../backend && pip install -r requirements.txt
  ```
- **Pre-Deploy / Release Command (Migrations):**
  ```bash
  cd backend && flask db upgrade
  ```
- **Start Command:**
  ```bash
  cd backend && gunicorn wsgi:app --workers 1 --threads 4 --timeout 60 --bind 0.0.0.0:$PORT
  ```
- **Health Check Path:** `/api/v1/health`

*(Note: On Render Free tier, services spin down on idle and persistent disks are unavailable; upgrading to Starter enables persistent disk storage and always-on APScheduler jobs. Local/S3 object storage interface keeps this migration effortless.)*

---

## 3. Environment Variables (`.env.example` — NEVER Commit Secrets)

| Variable | Purpose | Dev Default | Prod Notes |
|---|---|---|---|
| `FLASK_ENV` | Runtime mode | `development` | `production` |
| `SECRET_KEY` | Flask signing key | *(generate random)* | Strong 32+ byte secret in Render |
| `DATABASE_URL` | PostgreSQL URI | Local PG URI | Render PostgreSQL internal URL |
| `SESSION_COOKIE_SECURE` | HTTPS-only cookie | `false` (localhost only) | **`true`** (mandatory) |
| `SESSION_TTL_HOURS` | Session duration | `12` | Configurable |
| `RUN_SCHEDULER` | Enable APScheduler | `true` | `true` (1 worker) / `false` (multi) |
| `PRIVATE_STORAGE_DIR` | Private upload root | `./private_uploads` | `/var/data/uploads` (or S3 vars) |
| `EMAIL_PROVIDER` | Email backend | `console` | `smtp` or `resend` |
| `EMAIL_FROM` / `SMTP_*` / `RESEND_API_KEY` | Prod email settings | Blank | Set only in Render dashboard |
| `RAZORPAY_MODE` | Payment toggle | `unconfigured` / `test` | `test` (test keys only initially) |
| `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` | Razorpay test API | Blank | Set via env when testing checkout |
| `RAZORPAY_WEBHOOK_SECRET` | HMAC verification | Blank | Required for live webhook calls |
| `AI_PROVIDER` / `AI_MODEL` / `AI_API_KEY` | LLM backend | Blank | Optional until Phase 7 |
| `AI_MONTHLY_TOKEN_CAP` | Spend guard | `500000` | Adjust per budget |
| `DEMO_MANAGEMENT_PASSWORD` | Seed script only | *(user sets in `.env`)* | **Never seed demo on real prod** |
| `DEMO_SECURITY_PASSWORD` | Seed script only | *(user sets in `.env`)* | **Never seed demo on real prod** |
| `DEMO_RESIDENT_PASSWORD` | Seed script only | *(user sets in `.env`)* | **Never seed demo on real prod** |

---

## 4. First-Time Production Bootstrap Steps
1. Create Render PostgreSQL + Web Service from `render.yaml` and fill env vars in the Render dashboard (**never paste secrets into chat or Git**).
2. Confirm `flask db upgrade` succeeded automatically.
3. Run `flask create-management` once in Render Shell to create the initial real Management account.
4. *(Staging/Demo only)* Run `flask seed-demo` only if you want *Green Meadows Residency* demo data labeled `"Demo data"`.
5. Register `/api/v1/webhooks/razorpay` in Razorpay Test Mode dashboard pointing to `https://<your-app>.onrender.com/api/v1/webhooks/razorpay`.
6. Verify `/api/v1/health`, HTTPS cookie flags (`HttpOnly`, `Secure`, `SameSite=Lax`), security headers, login redirect, and file upload permissions.

---

## 5. Backups & Data-Retention Notes
- **Database Backups:** Enable Render PostgreSQL daily automated backups (plus periodic manual `pg_dump --format=custom` exports before major migrations). Test restore quarterly against a scratch database.
- **Uploaded Files:** Back up `PRIVATE_STORAGE_DIR` (Render disk snapshot or S3 bucket versioning).
- **Retention Defaults (`[DECISION NEEDED]`):**
  - Financial ledger, invoices, payments, receipts: **7–8 years** (immutable; compliance aligned).
  - Audit logs & login history: **2 years** (rolling archive after).
  - Moved-out residents & archived staff records: retained for historical integrity (personal contact fields optionally anonymized on formal request while preserving ledger references).
  - Expired sessions & consumed reset tokens: purged daily by `session_cleanup`.
  - Visitor & domestic help gate logs: **12 months** active retention (proposed default).
