# ApartmentConnect — Phased Delivery Roadmap

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Operating Rule:** Build **one phase at a time**. After every phase: run app → test in browser (phone/tablet/desktop) → fix issues → run automated checks → commit to Git → report pass/fail → **wait for user approval** before beginning the next phase.  
> **Prioritization:** Core apartment management first (**Release 1** + **Phase 4**); operational and community extensions next (**Phases 5–6**); water alerts, AI, Management 3D, analytics & Render deployment polish last (**Phase 7**).

---

## Release 1 — Core Foundation (Must Finish & Demonstrate First)

### Phase 1A — Foundation, Design System, 3D Homepage, Auth & Three Dashboards
- Initialize Git repo, monorepo scaffold (`backend/`, `frontend/`, `tests/`), `.env.example`, `.gitignore`.
- PostgreSQL + SQLAlchemy + Alembic initial migrations: `society_settings`, `users`, `user_sessions`, `password_reset_tokens`, `login_history`, `audit_logs`, `blocks`, `flats`, `flat_residencies`, `notifications`, `private_files`, `contact_inquiries`.
- CLI commands: `flask create-management`, `flask seed-demo` (*Green Meadows Residency*, 48 flats, Blocks A/B/C, fictional `@example.com` emails, `is_demo = true`, passwords from `.env`).
- Auth stack: single login + server-side role redirect, resident self-registration (`pending`), Management approval/rejection, password reset (console email capture), Argon2id, HttpOnly/SameSite/Secure cookies, CSRF, rate limiting, suspicious-login alerts.
- Design system (`Manrope`/`Inter`, Deep Teal/Warm Ivory/Sage/Soft Grey/Charcoal/Lavender tokens, accessible badges, single shadow, glass rules).
- **Public Homepage** with lazy-loaded procedural 3D hero, public-only clickable block info cards, pause toggle, reduced-motion & static fallback, all 17 features grouped, FAQ, contact form.
- **All 3 Dashboard Shells** (Management, Resident, Security) with live derived overview KPIs (`<= 4`), flats/blocks/residents CRUD, move-in/move-out access revocation, audit logs, settings, and unbuilt modules clearly hidden or labeled `"Coming in Phase N"`.
- **Exit Gate:** `pytest` auth/role/CSRF/redirect tests + Playwright phone/tablet/desktop check of 3D homepage, login redirect, registration approval flow, and fallback.

### Phase 1B — Notices, Complaints & Escalation
- **Notices:** Categories, priority, expiry, pin, read status tracking; APScheduler `notice_expiry` job.
- **Complaints:** Categories, private validated photo upload, assignment to staff/user placeholder (full staff CRUD arrives Phase 4; minimal seeded staff records Suresh/Lakshmi/Manju linked here so the demo path works cleanly without dead ends!), state machine `open → in_progress → resolved → closed | reopened`, full history timeline, comments, notifications.
- **Escalation:** Configurable time limits by priority in `society_settings`; APScheduler `complaint_escalation` job (with PG advisory lock) flags overdue complaints and notifies Management.
- **Mandatory E2E Demo Path:** *Priya Sharma raises a complaint → Ananya Rao assigns it to Suresh and resolves it → Priya sees it resolved.*
- **Exit Gate:** Automated escalation + ownership tests + Playwright E2E demo path passing across breakpoints.

### Phase 1C — Facility Booking, Maintenance Payments & Receipts
- **Facility Booking:** Clubhouse, Gym, Badminton Court; slots, capacities, approval flow, cancellation; PostgreSQL row lock + overlap constraint preventing double booking.
- **Maintenance Billing & Payments:** Monthly dues generation job (`YYYY-MM`, billing contact rule, integer paise, unique constraint), one-time late fee job, **Razorpay Test Mode** provider (`unconfigured` honest state when keys absent), HMAC-SHA256 raw-body webhook + idempotency table, immutable `payments` & `ledger_entries` triggers, downloadable ReportLab PDF receipts.
- **Exit Gate:** Concurrency double-booking test, HMAC signature + duplicate webhook replay test, receipt download test. **Release 1 live demo & explicit approval before Phase 4.**

---

## Later Phases (One at a Time, After Approval)

### Phase 4 — Staff CRUD, Salaries, Domestic Help & Financial Dashboard
- Full **Staff CRUD** (`security`, `maid`, `cleaner`, `maintenance`, `electrician`, `plumber`, `other`): add, view, edit (incl. contact numbers & role), block/duty assignments, attendance, immutable salary payouts linked to ledger, deactivate/archive, guarded permanent delete (zero history + confirmation).
- **Domestic Help:** Registered workers linked to flats, gate entry/exit logs.
- **Financial Transparency Dashboard:** Collections, expenses, salaries (**totals only for Residents**), ledger adjustments (reason + author), live balance, monthly charts, escaped CSV export.
- **Exit Gate:** Security receives `403` on all finance/salary routes; safe staff delete vs `409` history block verified; ledger immutability DB trigger verified.

### Phase 5 — Parcels, Parking, Service Directory/Booking & Security Ops
- **Parcels:** Security logs arrival, resident notified, collection verified via hashed one-time code (rate-limited).
- **Parking:** 60 slots, allocations, visitor slots, partial unique index preventing double allocation.
- **Service Directory & Booking:** Providers CRUD, resident booking lifecycle (`request → confirm → complete/cancel → rate`).
- **Security Ops:** Large touch-target visitor logging (entry/exit) and security incident reporting + activity timeline.
- **Exit Gate:** Parcel OTP, double-allocation block, and tablet Security touch workflow verified.

### Phase 6 — Marketplace, Community Help, Events & Voting
- **Marketplace:** Searchable listings, private validated photos, mark sold, report, Management moderation.
- **Community Help:** Requests, volunteer, status updates, report/moderation.
- **Events:** Create, DB-locked capacity registration, cancel, Management attendee list.
- **Voting:** Unique `(poll_id, flat_id)` participation table + unlinked anonymous ballots table; deadline close; aggregate results **only after close**.
- **Exit Gate:** Duplicate vote constraint & structural anonymity test (no UI/API/report exposes voter choices).

### Phase 7 — Water Alerts, ApartmentConnect AI, Management 3D, Analytics & Deployment
- **Water Alerts:** Manual tank readings, configurable thresholds, alerts, clearly labelled `simulator` option.
- **ApartmentConnect AI:** Floating button + responsive chat panel (full screen on phones), `LLMProvider` interface, permission-scoped tools (zero SQL), prompt-injection guardrails, human-confirmation mutations, rate limits/usage caps, honest unavailable state.
- **Management 3D Building View:** DB-driven procedural campus (`blocks` table), block highlight, permitted resident/occupancy/parking/facility/water overlay, accessible List View parity, pause & fallback.
- **Analytics & Hardening:** Complete Management reports, full security audit against `security-checklist.md`, full Playwright + `pytest` run across `testing-checklist.md`, Render deployment blueprint (`render.yaml`), README with setup/migrations/seed/deployment/backup/data-retention docs.
