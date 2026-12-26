# ApartmentConnect — System Architecture

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval. No application code exists yet.  
> **Scope:** Full specification preserving every requirement in `ApartmentConnect_Antigravity_Prompt.md` (17 modules, 3 dashboards, ApartmentConnect AI, 3D Public Home & Management view).

---

## 1. Architectural Principles

1. **Same-Site First:** In production on Render, a single web service serves both the built React SPA and the Flask REST API (`/api/v1/*`) from the same origin. In local development, Vite proxies `/api/v1/*` to Flask. This guarantees `HttpOnly`, `Secure`, `SameSite=Lax` cookies and strict CSRF protection without fragile cross-origin setups.
2. **Modular Flask Blueprints:** Each domain module maps cleanly to a blueprint (`routes.py`), service layer (`service.py`), Marshmallow schemas (`schemas.py`), and SQLAlchemy models (`models.py`), isolating business rules from HTTP handling.
3. **Database as Source of Truth:** Counts (residents, staff, occupancy, parking) are calculated live from database records. Concurrency-sensitive operations (facility bookings, parking allocations, voting) are enforced by PostgreSQL constraints and row locks (`SELECT ... FOR UPDATE`), never UI checks alone.
4. **Immutable Financial Core:** Monetary values are stored as integer paise (`BIGINT`). Payment and ledger tables are append-only; corrections are recorded as explicit adjustment entries referencing the original entry with reason and author.
5. **Security by Default:** Deny-by-default authorization on every endpoint, ownership verification on every record query, private file storage outside public static assets, strict role isolation for `Security`, and zero raw SQL generation in the AI assistant.
6. **Progressive Delivery:** Unbuilt modules are hidden or clearly marked `"Coming in Phase N"` — no dead controls, hardcoded KPIs, or fake success responses.

---

## 2. High-Level System Diagram

```mermaid
flowchart TB
    subgraph Client["Browser Client (Desktop / Tablet / Mobile)"]
        SPA["React 18+ / Vite / TypeScript SPA\nTailwind CSS + TanStack Query + React Router"]
        Motion["2D UI Motion\nFramer Motion"]
        ThreeD["Lazy-Loaded 3D Scenes\nThree.js + React Three Fiber + drei + GSAP\n(Public Home & Management View ONLY)"]
        SPA --- Motion
        SPA --- ThreeD
    end

    subgraph Edge["Render Web Service (Single Origin / Same-Site)"]
        Gunicorn["Gunicorn WSGI Server"]
        Flask["Flask Application Factory\nREST API under /api/v1/* + SPA Static Fallback"]
        Scheduler["APScheduler Background Worker\n(Single-Instance / PG Advisory Lock)"]
        Gunicorn --> Flask
        Flask -.-> Scheduler
    end

    subgraph Data["Persistence & Private Storage"]
        PG["PostgreSQL\n(SQLAlchemy + Alembic Migrations)"]
        Storage["Private File Storage\n(Local Private Dir / Render Disk / Optional S3)"]
    end

    subgraph External["External Integrations (Env-Configured Interfaces)"]
        Razorpay["Razorpay Test Mode API\n& HMAC-Verified Webhooks"]
        LLM["LLM Provider Interface\n(OpenAI / Gemini / Anthropic via .env)"]
        Email["Email Provider Interface\n(Dev: Console Capture | Prod: SMTP/Resend)"]
    end

    SPA -- "HTTPS / Same-Site Cookie + CSRF" --> Gunicorn
    Flask --> PG
    Flask --> Storage
    Scheduler --> PG
    Flask --> Razorpay
    Razorpay -- "POST /api/v1/webhooks/razorpay\n(Raw Body HMAC + Idempotency)" --> Flask
    Flask --> LLM
    Flask --> Email
    Scheduler --> Email
```

---

## 3. Component Responsibilities

### 3.1 Frontend (`frontend/`)
- **Core:** React + Vite + TypeScript + Tailwind CSS.
- **Routing:** React Router v6/v7 with role-aware route guards (`Public`, `Auth`, `Management`, `Resident`, `Security`). Server redirects determine post-login destination via `/api/v1/auth/me`.
- **Data Fetching:** TanStack Query manages caching, optimistic UI where safe (never for immutable financial operations), retries, and loading/empty/error states.
- **Forms & Validation:** Typed API client + inline client-side hints mirroring Marshmallow rules (backend remains authoritative).
- **Animation Split (Strict Separation):**
  - **GSAP:** 3D camera transitions, orbit choreography, and homepage scroll triggers for the 3D scene only.
  - **Framer Motion:** 2D UI page/drawer/modal/list transitions only.
- **3D Engine:** Lazy-loaded code-split bundles (`React.lazy` + `Suspense`) containing procedural Three.js/R3F geometry so core text and controls render immediately before WebGL initializes. Strictly restricted to the Public Homepage and Management Building View.

### 3.2 Backend (`backend/`)
- **Flask Application Factory (`create_app`):** Configures environment (`development`, `testing`, `production`), logging, CORS (disabled in same-site prod; strict dev proxy), CSRF protection, security headers, rate limiter, DB session lifecycle, blueprints, CLI commands, and error handlers.
- **REST Prefix:** All API endpoints live under `/api/v1/...`.
- **Validation:** Marshmallow schemas validate every request body and query parameter, returning structured JSON error envelopes:
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Human-readable summary",
      "details": { "field": ["Reason"] },
      "request_id": "uuid"
    }
  }
  ```
- **ORM & Migrations:** SQLAlchemy 2.x with typed models and Alembic (`Flask-Migrate`) managing every schema change, unique constraint, partial index, and immutability trigger.
- **CLI Commands:**
  - `flask create-management` — bootstraps the first Management account (prompts or reads env vars; refuses to print plaintext secrets).
  - `flask seed-demo` — loads fictional *Green Meadows Residency* demo data (passwords read strictly from `.env`, records marked `is_demo = true`).
  - `flask run-job <job_name>` — manual trigger for any APScheduler job (testing/ops).

### 3.3 Database (`PostgreSQL`)
- **Primary Store:** Relational integrity via foreign keys, `CHECK` constraints, partial unique indexes, and explicit transactions.
- **Server-Side Sessions:** `user_sessions` table stores opaque CSPRNG session token hashes (never raw tokens), expiry, user ID, IP, user-agent, and revocation timestamp.
- **Advisory Locks:** Background jobs use PostgreSQL `pg_try_advisory_lock` so running multiple Gunicorn workers or deploying overlapping containers never double-executes billing or escalation jobs.
- **Immutability Triggers:** PostgreSQL `BEFORE UPDATE OR DELETE` trigger on `payments` and `ledger_entries` prevents destructive edits at the database layer (even against accidental app bugs).

### 3.4 Background Jobs (`APScheduler`)
- **Initial Choice:** APScheduler runs inside a dedicated scheduler guard (or separate Render Background Worker in paid tier / single-worker Guard in starter tier) using **SQLAlchemy job coordination + PostgreSQL advisory locks**.
- **Scheduled Jobs:**

| Job | Schedule | Responsibility | Phase |
|---|---|---|---|
| `complaint_escalation` | Every 15 min | Checks open/in-progress complaints against configurable priority SLA limits; marks escalated, logs history, notifies Management. | 1B |
| `notice_expiry` | Hourly | Archives/deactivates notices past `expires_at`. | 1B |
| `monthly_dues_generation` | Monthly (1st, 00:30 IST) | Generates maintenance bills (integer paise) per active flat's billing contact using current settings (idempotent via unique `(flat_id, billing_period)`). | 1C |
| `late_fee_application` | Daily (00:45 IST) | Applies one-time configured late fee to unpaid overdue invoices past due date + grace period (idempotent). | 1C |
| `session_cleanup` | Daily | Removes expired sessions and consumed/expired password-reset tokens. | 1A |
| `water_threshold_check` | Every 30 min | Evaluates latest manual/simulated readings against thresholds and sends alerts. | 7 |
| `booking_no_show_cleanup` | Every 30 min | Releases expired pending facility bookings if configured. | 1C |

> **[DECISION NEEDED]** In a multi-worker Gunicorn deployment on Render's free/starter tier, running APScheduler in-process with `pg_try_advisory_lock` avoids extra infrastructure cost. Proposed default: start with **1 Gunicorn worker + threads + `pg_try_advisory_lock`** on Render Starter/Free, and allow toggling `RUN_SCHEDULER=false` if moved to a separate Render Cron Job or Worker later.

### 3.5 Payment Integration (`Razorpay Test Mode`)
- Abstracted behind `PaymentProvider` interface (`backend/app/modules/payments/provider.py`).
- **Modes:**
  - `razorpay_test` (default): creates real Razorpay **test-mode** orders when `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` are set in `.env`.
  - `unconfigured` (initial local dev before keys exist): API cleanly returns `503 PAYMENT_PROVIDER_NOT_CONFIGURED` for live checkout while showing clear UI guidance; **never fakes a successful payment**. Automated tests exercise real HMAC-SHA256 signature verification and duplicate-webhook idempotency using synthetic test secrets inside `pytest`.
- **Webhook Guarantee:** Raw bytes read prior to JSON parsing for HMAC-SHA256 check (`X-Razorpay-Signature`). Event ID stored in `webhook_events` with unique constraint.

### 3.6 Email Notification Interface
- Abstracted behind `EmailProvider` interface (`backend/app/services/email.py`).
- **Development Default:** `ConsoleEmailProvider` prints formatted email metadata, subject, recipient, and dev reset links cleanly to the local server console (never exposed in API responses).
- **Production Configurable:** `SMTPEmailProvider` or `ResendEmailProvider` toggled purely via `EMAIL_PROVIDER` env var (`console`, `smtp`, `resend`).

### 3.7 Private File Storage
- Abstracted behind `StorageProvider` interface (`backend/app/services/storage.py`).
- **Development / Render Disk:** Files written outside web root (`PRIVATE_STORAGE_DIR`, e.g., `/var/data/apartmentconnect_uploads`) using UUID filenames and no executable permissions.
- **Serving:** Every download routes through an authenticated Flask endpoint that verifies role + record ownership before streaming with `X-Content-Type-Options: nosniff` and `Content-Disposition`.
- **Production Option:** Swappable to S3-compatible storage (Cloudflare R2 / AWS S3 / Backblaze B2) via env vars if Render persistent disk is not desired.

### 3.8 ApartmentConnect AI Architecture (Phase 7)
- Abstracted behind `LLMProvider` interface (`backend/app/modules/ai/provider.py`).
- The backend orchestrates tool-calling strictly through existing domain services scoped to `current_user`.
- If `AI_PROVIDER_API_KEY` is missing or the upstream LLM errors/times out, `/api/v1/ai/chat` returns a structured graceful unavailability response (`503 AI_UNAVAILABLE`).

### 3.9 PDF Receipt Generation
- **Proposed Default:** **ReportLab** (pure Python, zero native OS binary requirements on Windows dev machines or Linux Render containers) generates receipts on demand or stores immutable receipt snapshots in private storage linked to verified payments.

---

## 4. Request Lifecycle (Typical Authenticated Call)

```mermaid
sequenceDiagram
    participant Browser
    participant Flask
    participant Auth as Auth & CSRF Middleware
    participant Service as Domain Service
    participant DB as PostgreSQL

    Browser->>Flask: POST /api/v1/complaints (Session Cookie + X-CSRF-Token)
    Flask->>Auth: Validate session cookie hash, expiry, active user
    Auth->>Auth: Validate CSRF token matches session
    Auth->>Auth: Check role permission & rate limit
    Auth->>Service: Dispatch validated Marshmallow payload + current_user
    Service->>DB: Enforce ownership & state transitions inside transaction
    DB-->>Service: Committed row + audit log row
    Service-->>Flask: Serialized DTO (no internal secrets)
    Flask-->>Browser: 201 Created + JSON response
```

---

## 5. Key Architectural Decisions (Summary & Open Approvals)

| Area | Decision | Status |
|---|---|---|
| Same-site hosting | Single Render Web Service serving Flask API + Vite `dist/` | Proposed Default (Approved Direction) |
| Background jobs | APScheduler + PostgreSQL advisory lock (1 worker + threads initially) | Approved Direction |
| Payments | Razorpay test mode only; clean `unconfigured` state without keys | Approved Direction |
| Email | Console capture in dev; configurable SMTP/API in prod | Approved Direction |
| PDF engine | ReportLab (Windows + Render friendly) | **[DECISION NEEDED]** |
| File storage | Local private dir on dev / Render persistent disk (S3 interface ready) | **[DECISION NEEDED]** |
| Timezone | Store all timestamps in UTC (`TIMESTAMPTZ`); display/schedule billing in `Asia/Kolkata` (IST) | **[DECISION NEEDED]** |
