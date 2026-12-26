# ApartmentConnect — Repository & Folder Structure

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval. No application code exists yet.

---

## 1. Monorepo Layout

Keeping frontend, backend, tests, and docs in one repository simplifies Git phase commits, Render single-service builds, and end-to-end Playwright verification.

```text
apartment-connect/
├── ApartmentConnect_Antigravity_Prompt.md   # Master specification (source of truth)
├── README.md                                # Setup, migrations, seed, deploy, backup notes
├── render.yaml                              # Render Blueprint (Web Service + PostgreSQL)
├── .env.example                             # Documented environment variable template (NO secrets)
├── .gitignore                               # Excludes .env, node_modules, venv, uploads, dist
├── docs/                                    # 16 planning documents (this folder)
│   ├── architecture.md
│   ├── folder-structure.md
│   ├── er-diagram.md
│   ├── api-list.md
│   ├── auth-design.md
│   ├── permission-matrix.md
│   ├── management-crud-design.md
│   ├── ai-design.md
│   ├── 3d-scene-design.md
│   ├── design-system.md
│   ├── ui-spec.md
│   ├── responsive-strategy.md
│   ├── roadmap.md
│   ├── security-checklist.md
│   ├── testing-checklist.md
│   └── deployment-plan.md
│
├── backend/
│   ├── pyproject.toml                       # Python dependencies & tooling config
│   ├── requirements.txt                     # Locked/pinned deps for Render build
│   ├── wsgi.py                              # Gunicorn entry point
│   ├── migrations/                          # Alembic / Flask-Migrate versions
│   │   ├── alembic.ini
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── __init__.py                      # create_app() factory + SPA fallback handler
│   │   ├── config.py                        # Dev / Testing / Production env configs
│   │   ├── extensions.py                    # db, migrate, limiter, scheduler singletons
│   │   ├── cli.py                           # create-management, seed-demo, run-job commands
│   │   ├── errors.py                        # Global JSON error handlers + request IDs
│   │   ├── core/
│   │   │   ├── authz.py                     # @require_auth, @require_role, ownership helpers
│   │   │   ├── csrf.py                      # Synchronizer token CSRF validation
│   │   │   ├── audit.py                     # Audit log & suspicious-login helpers
│   │   │   ├── money.py                     # Integer paise helpers (zero float math)
│   │   │   ├── pagination.py                # Cursor/page query helper
│   │   │   ├── security.py                  # Argon2 hashing, CSPRNG tokens, headers
│   │   │   └── validators.py                # Shared Marshmallow validators (uploads, phones, enums)
│   │   ├── services/
│   │   │   ├── email.py                     # EmailProvider (Console / SMTP / Resend)
│   │   │   ├── storage.py                   # StorageProvider (Private local disk / S3 option)
│   │   │   ├── notifications.py             # In-app notification dispatcher
│   │   │   ├── pdf_receipts.py              # ReportLab receipt builder
│   │   │   └── scheduler.py                 # APScheduler registration + PG advisory lock
│   │   ├── modules/                         # One blueprint folder per domain module
│   │   │   ├── auth/                        # Login, logout, register, reset, sessions, me
│   │   │   ├── users/                       # Pending approvals, profiles, admin account mgmt
│   │   │   ├── property/                    # Society settings, blocks, floors, flats, occupancies
│   │   │   ├── staff/                       # Staff CRUD, block/duty assignments, attendance, salaries
│   │   │   ├── notices/                     # Notice board, pinning, expiry, read receipts
│   │   │   ├── complaints/                  # Complaints, photos, workflow, history, escalation
│   │   │   ├── facilities/                  # Facilities, slots, bookings (DB-locked)
│   │   │   ├── payments/                    # Dues, Razorpay provider, webhooks, receipts, ledger
│   │   │   ├── finance/                     # Expenses, salaries rollups, adjustments, charts, export
│   │   │   ├── domestic_help/               # Workers, linked flats, entry/exit logs
│   │   │   ├── parcels/                     # Parcel logging, OTP verification, collection
│   │   │   ├── parking/                     # Slots, allocations, visitor slots
│   │   │   ├── services_hub/                # Service directory & service bookings + ratings
│   │   │   ├── security_ops/                # Visitors, incidents, guard shift activity timeline
│   │   │   ├── marketplace/                 # Listings, photos, sold status, report, moderation
│   │   │   ├── community_help/              # Help requests, volunteers, status, report
│   │   │   ├── events/                      # Events, registrations, capacity, attendees
│   │   │   ├── voting/                      # Polls, anonymous participation/ballots, results
│   │   │   ├── water/                       # Tanks, manual readings, thresholds, simulator flag
│   │   │   ├── analytics/                   # Derived live KPIs, reports, dashboard summaries
│   │   │   ├── audit/                       # Audit logs & login history endpoints (Management)
│   │   │   ├── contact/                     # Public Home contact form endpoint
│   │   │   ├── files/                       # Authenticated private file download endpoint
│   │   │   └── ai/                          # LLMProvider interface, scoped tools, chat, rate caps
│   │   └── seeds/
│   │       └── demo_seed.py                 # Green Meadows Residency fictional demo data
│   └── tests/
│       ├── conftest.py                      # Test PostgreSQL DB, client, CSRF, role fixtures
│       ├── test_auth_security.py
│       ├── test_permissions_matrix.py
│       ├── test_staff_crud.py
│       ├── test_complaints_escalation.py
│       ├── test_facilities_concurrency.py
│       ├── test_payments_webhooks.py
│       ├── test_finance_ledger.py
│       ├── test_parcels_parking.py
│       ├── test_voting_secrecy.py
│       ├── test_ai_permissions.py
│       └── test_module_*.py                 # Dedicated tests per remaining module
│
├── frontend/
│   ├── index.html                           # Manrope/Inter fonts + app metadata
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts                       # Dev proxy /api -> Flask + manual chunks for 3D
│   ├── tailwind.config.ts                   # Architectural design tokens (palette, scale, radii)
│   ├── postcss.config.js
│   ├── public/
│   │   └── fallback/                        # Static architectural SVG/PNG fallback for WebGL failure
│   └── src/
│       ├── main.tsx
│       ├── App.tsx                          # Router + QueryClient + Auth/Toast/AI providers
│       ├── index.css                        # Design tokens, base typography, reduced-motion helpers
│       ├── api/
│       │   ├── client.ts                    # Fetch wrapper (credentials: include, CSRF header)
│       │   ├── endpoints/                   # Typed API functions per backend module
│       │   └── types/                       # Shared TS interfaces matching API DTOs
│       ├── hooks/
│       │   ├── useAuth.ts
│       │   ├── useMediaQuery.ts
│       │   ├── useReducedMotion.ts
│       │   └── usePageVisibility.ts
│       ├── components/
│       │   ├── ui/                          # Button, Input, Card, Badge, Modal, Drawer, Table, Skeleton
│       │   ├── layout/                      # PublicNavbar, DashboardShell, Sidebar, BottomNav, MobileMenu
│       │   ├── feedback/                    # LoadingState, EmptyState, ErrorState, DemoDataBadge
│       │   ├── charts/                      # Accessible Recharts/SVG finance & analytics charts
│       │   ├── forms/                       # FileUpload, PaiseInput, DateRange, ConfirmDialog
│       │   └── ai/                          # Floating AI button + responsive chat panel (Phase 7)
│       ├── three/                           # STRICTLY isolated 3D code (lazy-loaded chunks)
│       │   ├── core/                        # WebGLGuard, SceneCanvas, QualityManager, StaticFallback
│       │   ├── procedural/                  # BuildingBlock, WindowsInstanced, TreesInstanced, Grounds, Lamps
│       │   ├── home/                        # PublicCampusScene + GSAP scroll/camera controller
│       │   └── management/                  # ManagementCampusScene (DB-driven blocks) + InfoOverlay
│       ├── pages/
│       │   ├── public/                      # HomePage (3D hero + 17 features + FAQ + Contact)
│       │   ├── auth/                        # LoginPage, RegisterPage, ForgotPasswordPage, ResetPasswordPage
│       │   ├── management/                  # 18 views (overview, residents, staff, flats, building-3d, etc.)
│       │   ├── resident/                    # 15 views (welcome, flat, notices, complaints, payments, etc.)
│       │   └── security/                    # 6 touch-friendly views (entry/exit, parcels, visitors, etc.)
│       └── routes/
│           ├── ProtectedRoute.tsx           # Role guard + pending-resident notice
│           └── navConfig.ts                 # Role menus + phase visibility flags ("Coming in Phase N")
│
└── tests/
    └── e2e/                                 # Playwright multi-viewport suite (phone/tablet/desktop)
        ├── playwright.config.ts
        ├── fixtures/
        ├── home_3d.spec.ts
        ├── auth_roles.spec.ts
        ├── complaint_demo_path.spec.ts      # Priya -> Ananya -> Suresh -> Priya E2E
        ├── facilities_payments.spec.ts
        ├── staff_finance.spec.ts
        ├── security_ops.spec.ts
        ├── community_voting.spec.ts
        └── responsive_a11y.spec.ts
```

---

## 2. Backend Module Standard Convention

Every folder inside `backend/app/modules/<module_name>/` follows a uniform 4-file contract so the codebase stays predictable as it grows across all 7 phases:

```text
backend/app/modules/<module_name>/
├── __init__.py       # Blueprint registration hook
├── models.py         # SQLAlchemy 2.x models & constraints
├── schemas.py        # Marshmallow request/response schemas
├── service.py        # Business logic, ownership checks, audit writes, transactions
└── routes.py         # Thin HTTP controllers under /api/v1/<resource>
```

Additional helper files live strictly inside modules that need them:
- `payments/provider.py` (`PaymentProvider` / `RazorpayTestProvider` / `UnconfiguredPaymentProvider`)
- `complaints/jobs.py` (escalation sweep invoked by APScheduler)
- `ai/provider.py`, `ai/tools.py`, `ai/guardrails.py`

---

## 3. Private Storage Directory (Never Committed)

Outside `frontend/public/` and outside Flask's static folder:
```text
<PRIVATE_STORAGE_DIR>/
├── complaints/       # UUID-named validated images
├── marketplace/      # UUID-named validated images
├── receipts/         # Generated PDF snapshots (optional cache/archive)
└── staff_docs/       # Reserved for authorized Management files (if enabled)
```
On Render, `PRIVATE_STORAGE_DIR` points to a mounted persistent disk (e.g., `/var/data/uploads`).

---

## 4. Build & Static Serving Layout (Production)

During Render build:
1. `cd frontend && npm ci && npm run build` emits `frontend/dist/` (including code-split lazy chunks for `three/`).
2. Flask configures `static_folder` pointing to `frontend/dist/` for non-`/api/*` requests.
3. Unknown non-API paths fall back to `frontend/dist/index.html` so React Router deep links (`/management/complaints`, `/resident/payments`) work reliably.
4. Any unknown `/api/*` path returns a JSON `404` (never `index.html`).
