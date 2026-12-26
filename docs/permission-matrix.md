# ApartmentConnect — Role & Ownership Permission Matrix

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Rule:** Every API endpoint checks (1) active session, (2) role permission, and (3) record ownership/flat scope. Default action is **DENY (`403 Forbidden`)**.

Legend:
- **FULL** — Create, read, update, manage all records (subject to immutability/safe-delete rules)
- **CRUD** — Standard lifecycle within domain rules
- **READ** — View only
- **OWN** — Read/act strictly on records belonging to the user or their active linked flat(s)
- **GATE** — Operational non-financial subset needed by Security at the gate
- **AGG** — Aggregate totals only (no individual resident/staff breakdown)
- **NO** — Strictly forbidden (`403 Forbidden`; also excluded from UI nav and AI tools)

---

## 1. Master Matrix

| Resource / Action | Public | Management | Resident | Security | Special Rule |
|---|:---:|:---:|:---:|:---:|---|
| Public homepage / campus summary | READ | READ | READ | READ | Zero PII, aggregate counts only |
| Contact form submit | CREATE | READ / manage | CREATE | CREATE | Rate-limited |
| Self-register (resident) | CREATE | — | — | — | Starts `pending`; no auto-access |
| Approve / reject residents | NO | FULL | NO | NO | Audited |
| Create Mgmt / Security accounts | NO | FULL | NO | NO | Nobody can change own `role` |
| Society settings & capacities | NO | FULL | NO | NO | Changes apply to future bills only |
| Blocks & flats directory | NO | FULL | OWN / summary | GATE (codes only) | Move-out revokes active access |
| Flat billing contact override | NO | FULL | NO | NO | Default: tenant if rented, else owner |
| Staff CRUD (incl. phone/role edits) | NO | FULL | NO | GATE (name/type/shift) | **No salary/contact admin for Security** |
| Staff permanent delete | NO | GUARDED | NO | NO | Zero history + explicit confirm only |
| Staff block/duty assignments | NO | FULL | NO | READ (duty view) | Audited |
| Staff attendance | NO | FULL | NO | CREATE / READ | Gate check-in/out |
| Staff salaries & payment history | NO | FULL | **NO** (totals in finance only) | **NO** | Immutable payment rows |
| Domestic help workers & flat links | NO | FULL | OWN (linked flats) | GATE (entry/exit) | Entry/exit logged with actor |
| Notices | NO | FULL | READ + mark read | READ + mark read | Expired hidden for non-Mgmt |
| Complaints | NO | FULL (assign/status) | OWN (create, comment, close/reopen) | NO | Escalation auto-notifies Mgmt |
| Facility master settings | NO | FULL | READ | NO | Capacity editable by Mgmt |
| Facility bookings | NO | FULL (approve/reject) | OWN (request/cancel) | NO | DB-locked against overbooking |
| Maintenance invoices & dues | NO | FULL (generate/waive) | OWN (flat bills) | **NO** | Paise integer; immutable |
| Payments & Razorpay checkout | NO | READ (all) | OWN (pay flat dues) | **NO** | Signature verified + idempotent |
| Payment receipts (PDF) | NO | READ (all) | OWN (flat receipts) | **NO** | Private authenticated stream |
| Expenses, ledger & adjustments | NO | FULL (append-only) | AGG (summary only) | **NO** | No UPDATE/DELETE on ledger |
| Finance dashboard & monthly charts | NO | FULL | AGG (**salaries total only**) | **NO** | Export CSV is Mgmt-only |
| Parcels (log & OTP collect) | NO | FULL | OWN (read + OTP) | CREATE / COLLECT | OTP hashed; rate-limited |
| Parking slots & allocations | NO | FULL | OWN + visitor avail | GATE (visitor assign/release) | No double allocation (DB constraint) |
| Visitor entry / exit logs | NO | READ (all) | OWN (flat visitors) | CREATE / EXIT | Audited |
| Security incidents | NO | FULL | NO | CREATE / READ / notes | Mgmt reviews/resolves |
| Service directory (providers) | NO | FULL | READ | NO | Active providers only for Res |
| Service bookings & ratings | NO | READ / confirm / complete | OWN (create/cancel/rate) | NO | Rating `1–5` after completion |
| Marketplace listings & photos | NO | READ / moderate | CRUD (own) / report | NO | Private validated photos |
| Community help requests | NO | READ / moderate | CRUD (own) / volunteer / report | NO | Flagged items queue to Mgmt |
| Events & registrations | NO | FULL (+ attendee list) | READ / OWN register | NO | DB-locked capacity |
| Voting / polls | NO | FULL (create/close/results) | OWN (1 vote/flat) | NO | **Voter choices hidden from ALL roles** |
| Water tanks & thresholds | NO | FULL | READ (alerts/level) | READ (alerts/level) | Manual/simulator clearly labelled |
| Water tank readings | NO | CREATE / READ | READ | CREATE / READ | Labelled `manual` or `simulator` |
| Audit logs & login history | NO | READ | NO | NO | Immutable read-only trail |
| Management 3D building view | NO | FULL | NO | NO | Includes permitted resident details |
| In-app notifications | NO | OWN | OWN | OWN | Strictly scoped to `user_id` |
| Private files (`/api/v1/files/<id>`) | NO | Scoped | Scoped (own entity) | Scoped (gate entities) | Checked against parent entity |
| ApartmentConnect AI | NO | Full tools (incl. reports/finance) | Scoped flat/community tools | Operational gate tools only | **Inherits exact matrix above** |

---

## 2. Hard Security Invariants (Automated Test Targets)

1. `Security` MUST receive `403` on **every** endpoint under `/invoices`, `/payments`, `/finance`, `/staff/*/salary-payments`, `/users` (account administration), and `/audit-logs`.
2. `Resident A` MUST receive `403`/`404` when requesting `Resident B`'s flat details, complaints, invoices, receipts, parcels, bookings, visitors, or private uploaded files.
3. No user (including `Management`) can change their own `role` via `PATCH /api/v1/profile` or `PATCH /api/v1/users/<self>`.
4. No endpoint (including `Management` reports, exports, or AI tools) can return which flat or user selected which option in a poll.
5. `Pending`, `Rejected`, `Deactivated`, or `Moved-out` users cannot access dashboard endpoints; existing sessions are invalidated immediately on status change.
6. AI tool execution passes `current_user` directly into the same domain service methods used by REST routes — zero privilege escalation path exists.
