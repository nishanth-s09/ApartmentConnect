# ApartmentConnect — Security Checklist

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Rule:** Every applicable check is verified during **every phase**, not deferred until the end.

---

## 1. Authentication & Sessions
- [ ] Passwords hashed strictly with **Argon2id**; plaintext passwords never logged or returned.
- [ ] First Management account created strictly via CLI (`flask create-management`).
- [ ] Server-side sessions stored as SHA-256 token hashes in PostgreSQL.
- [ ] Cookies set `HttpOnly`, `SameSite=Lax`, and `Secure=True` in production (HTTPS).
- [ ] CSRF synchronizer token enforced on every mutating endpoint (except HMAC-verified Razorpay webhook).
- [ ] Login, register, password-reset, and parcel OTP endpoints are rate-limited.
- [ ] Password-reset tokens are CSPRNG, hashed at rest, expiring (30 min), and single-use; requests return generic responses to block enumeration.
- [ ] Logout, password reset, deactivation, and move-out revoke active sessions immediately.
- [ ] Login history records success/failure + IP/UA; suspicious logins trigger in-app + email alerts.

## 2. Authorization & Role Isolation
- [ ] Deny-by-default decorators applied to every `/api/v1/*` blueprint route.
- [ ] Ownership/flat scope enforced in SQL queries (prevents IDOR across flats/users).
- [ ] Users cannot modify their own `role` or `status`.
- [ ] `Security` blocked (`403`) from all finance, invoice, payment, receipt, salary, user-admin, and audit endpoints.
- [ ] `Pending` / `Rejected` / `Deactivated` / `Moved-out` users cannot access protected dashboards.
- [ ] Public homepage 3D endpoint (`/api/v1/public/campus`) exposes zero PII.
- [ ] Voting never stores or returns flat-to-option mapping across UI, API, exports, or AI tools.

## 3. Data Integrity, Payments & Financial Safety
- [ ] Money stored strictly as `BIGINT` integer paise (zero floating-point currency math).
- [ ] `payments` and `ledger_entries` protected by PostgreSQL triggers blocking `UPDATE`/`DELETE`.
- [ ] Corrections implemented exclusively as new `adjustment` ledger rows with required reason + author.
- [ ] Razorpay webhooks verified with HMAC-SHA256 against **raw request body bytes** using constant-time comparison (`hmac.compare_digest`).
- [ ] Duplicate webhooks ignored idempotently via `UNIQUE (provider, event_id)`.
- [ ] Staff permanent delete blocked (`409`) whenever any historical rows exist; requires explicit confirmation.
- [ ] CSV exports escape leading `=`, `+`, `-`, `@` to neutralize formula injection.

## 4. Input Validation, Files & Web Hardening
- [ ] Marshmallow validates every JSON/query payload; unknown fields rejected (`EXCLUDE` / `RAISE`).
- [ ] Parameterized SQLAlchemy queries only — zero string-concatenated SQL.
- [ ] File uploads validate extension allowlist, size limit, and **magic bytes / image decoding** (Pillow verification), stored with UUID keys outside the public web root.
- [ ] Private file downloads check parent record permission and set `X-Content-Type-Options: nosniff`.
- [ ] CSP, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and production HSTS headers enabled.
- [ ] No real secrets, API keys, or demo passwords committed to Git (`.env` gitignored; `.env.example` contains placeholders only).

## 5. ApartmentConnect AI Safety
- [ ] LLM API keys remain strictly server-side behind `LLMProvider`.
- [ ] AI never executes generated SQL; uses whitelisted permission-scoped backend services only.
- [ ] DB text (complaints, notices, marketplace, comments) wrapped and labeled as untrusted data against prompt injection.
- [ ] Mutating AI actions always require explicit user confirmation via `ai_pending_actions`.
- [ ] Financial and count metrics passed verbatim from DB tools — zero LLM arithmetic or fabrication.
- [ ] Rate limits, daily user caps, and monthly budget caps enforced; graceful unavailability UI when unconfigured.

## 6. Out of Scope Confirmation
- [ ] **CCTV integration is strictly out of scope** (no camera streams, RTSP creds, or device endpoints built).
