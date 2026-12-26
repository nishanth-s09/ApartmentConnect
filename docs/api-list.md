# ApartmentConnect — REST API Specification (`/api/v1`)

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Conventions:** JSON over HTTPS (same-site), `snake_case` keys, integer paise for money, ISO-8601 UTC timestamps, standard pagination `?page=1&per_page=20`, search `?q=...`, CSRF token header `X-CSRF-Token` on all mutating requests (`POST`, `PATCH`, `PUT`, `DELETE`).  
> **Auth Legend:** `Public` | `Auth` (any logged-in active user) | `Mgmt` (Management) | `Res` (Resident) | `Sec` (Security) | `Own` (record owner/flat member).

---

## 1. Auth, Sessions & Profile (Phase 1A)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Health check for Render (DB ping status only, no secrets). |
| `GET` | `/api/v1/auth/csrf` | Public | Issues CSRF token cookie/header payload for forms. |
| `POST` | `/api/v1/auth/register` | Public | Resident self-registration (`status=pending`). Rate-limited. |
| `POST` | `/api/v1/auth/login` | Public | Single login endpoint; creates session cookie; returns user + `redirect_path`. Rate-limited. |
| `POST` | `/api/v1/auth/logout` | Auth | Revokes current session & clears cookies. |
| `GET` | `/api/v1/auth/me` | Auth | Returns logged-in user, role, active flat links, enabled phase modules, CSRF token. |
| `POST` | `/api/v1/auth/password-reset/request` | Public | Always returns generic `200` (prevents email enumeration); sends token via email interface. |
| `POST` | `/api/v1/auth/password-reset/confirm` | Public | Validates expiring single-use token, updates Argon2 hash, revokes existing sessions. |
| `PATCH` | `/api/v1/profile` | Auth | Update own name/phone (cannot alter `role` or `status`). |
| `POST` | `/api/v1/profile/change-password` | Auth | Requires current password; revokes other sessions. |

---

## 2. Public Homepage & Contact (Phase 1A)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET` | `/api/v1/public/campus` | Public | Public-safe block layout, counts (aggregate totals only, **zero PII**), facility names for 3D hero. |
| `POST` | `/api/v1/public/contact` | Public | Stores public inquiry (rate-limited). |

---

## 3. Residents, Users, Blocks, Flats & Settings (Phase 1A)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET` | `/api/v1/settings` | Mgmt | Reads society settings (name, billing defaults, escalation SLAs, capacities). |
| `PATCH` | `/api/v1/settings` | Mgmt | Edits settings; future bills only. Audited. |
| `GET` | `/api/v1/users` | Mgmt | Filter by `role`, `status`, `q`. |
| `POST` | `/api/v1/users` | Mgmt | Creates Management or Security accounts (not self-role escalation). |
| `POST` | `/api/v1/users/<id>/approve` | Mgmt | Approves pending resident + optionally links to flat residency. |
| `POST` | `/api/v1/users/<id>/reject` | Mgmt | Rejects pending resident with reason. |
| `PATCH` | `/api/v1/users/<id>/status` | Mgmt | Deactivate / reactivate / archive account. Audited. |
| `GET` | `/api/v1/blocks` | Mgmt, Res (summary), Sec (codes) | Block list with live computed occupancy/flat counts. |
| `POST` | `/api/v1/blocks` | Mgmt | Add new block + scene position metadata. |
| `PATCH` | `/api/v1/blocks/<id>` | Mgmt | Edit block name/metadata. |
| `GET` | `/api/v1/flats` | Mgmt; Sec (number/block only) | Filter by `block_id`, `occupancy_status`, `q`. |
| `POST` | `/api/v1/flats` | Mgmt | Add flat. |
| `GET` | `/api/v1/flats/<id>` | Mgmt, Own | Details including residents & billing contact (resident sees own flat only). |
| `PATCH` | `/api/v1/flats/<id>` | Mgmt | Update billing contact override or metadata. |
| `POST` | `/api/v1/flats/<id>/residencies` | Mgmt | Link owner/tenant/family member with `move_in_date`. |
| `PATCH` | `/api/v1/residencies/<id>/move-out` | Mgmt | Sets `move_out_date`, revokes active access, preserves history. |
| `GET` | `/api/v1/audit-logs` | Mgmt | Filterable audit log (`actor`, `action`, `entity_type`, date range). |
| `GET` | `/api/v1/login-history` | Mgmt | Login attempts + suspicious login flags. |
| `GET` | `/api/v1/notifications` | Auth | Own in-app notifications. |
| `PATCH` | `/api/v1/notifications/<id>/read` | Own | Mark one read. |
| `POST` | `/api/v1/notifications/read-all` | Auth | Mark all read. |
| `GET` | `/api/v1/files/<id>` | Auth (scoped) | Streams private uploaded file after verifying parent entity permissions. |
| `GET` | `/api/v1/contact-inquiries` | Mgmt | View public contact form submissions. |
| `PATCH` | `/api/v1/contact-inquiries/<id>` | Mgmt | Mark read/resolved. |

---

## 4. Notices & Complaints (Phase 1B)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET` | `/api/v1/notices` | Auth | Filter by `category`, `priority`, `q`, `include_expired` (Mgmt). Includes `is_read`. |
| `POST` | `/api/v1/notices` | Mgmt | Create notice (category, priority, expiry, pin). |
| `PATCH` | `/api/v1/notices/<id>` | Mgmt | Edit / pin / unpin / expire. |
| `DELETE` | `/api/v1/notices/<id>` | Mgmt | Soft-deactivate / archive. |
| `POST` | `/api/v1/notices/<id>/read` | Auth | Marks notice read for current user. |
| `GET` | `/api/v1/complaints` | Mgmt (all), Res (own flat) | Filter by `status`, `priority`, `category`, `escalated`, `q`. |
| `POST` | `/api/v1/complaints` | Res (multipart/JSON) | Creates complaint w/ optional validated photo upload. |
| `GET` | `/api/v1/complaints/<id>` | Mgmt, Own | Details + full timeline history. |
| `PATCH` | `/api/v1/complaints/<id>/assign` | Mgmt | Assigns to staff record (e.g., Suresh); logs history & notifies. |
| `PATCH` | `/api/v1/complaints/<id>/status` | Mgmt, Own (close/reopen) | Enforces `open -> in_progress -> resolved -> closed | reopened`. |
| `POST` | `/api/v1/complaints/<id>/comments` | Mgmt, Own | Adds comment to complaint timeline. |
| `POST` | `/api/v1/complaints/<id>/photos` | Mgmt, Own | Attaches validated photo stored privately. |

---

## 5. Facilities & Maintenance Payments (Phase 1C)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET` | `/api/v1/facilities` | Mgmt, Res | Active facilities with hours, duration, capacity. |
| `POST` | `/api/v1/facilities` | Mgmt | Add facility. |
| `PATCH` | `/api/v1/facilities/<id>` | Mgmt | Edit capacity/hours/approval flag. |
| `GET` | `/api/v1/facilities/<id>/availability` | Mgmt, Res | Date-based slot availability. |
| `GET` | `/api/v1/facility-bookings` | Mgmt (all), Res (own) | Filter by `status`, `facility_id`, date range. |
| `POST` | `/api/v1/facility-bookings` | Res | DB-locked reservation (prevents overbooking). |
| `PATCH` | `/api/v1/facility-bookings/<id>/decision` | Mgmt | Approve or reject pending booking. |
| `POST` | `/api/v1/facility-bookings/<id>/cancel` | Mgmt, Own | Cancels booking before start time. |
| `GET` | `/api/v1/invoices` | Mgmt (all), Res (own flat) | Maintenance bills (paise). **Sec forbidden (403).** |
| `POST` | `/api/v1/invoices/generate` | Mgmt | Manual/idempotent run for billing period `YYYY-MM`. |
| `POST` | `/api/v1/invoices/<id>/waive` | Mgmt | Waives invoice with required reason (audited). |
| `POST` | `/api/v1/payments/create-order` | Res (billing contact/flat) | Creates Razorpay test order (returns `503` if unconfigured). |
| `POST` | `/api/v1/payments/verify` | Res | Verifies client-returned signature server-side & settles invoice. |
| `POST` | `/api/v1/webhooks/razorpay` | Public (HMAC) | Raw-body HMAC-SHA256 verification + idempotent event log. |
| `GET` | `/api/v1/payments` | Mgmt (all), Res (own flat) | Verified payment history. **Sec forbidden (403).** |
| `GET` | `/api/v1/payments/<id>/receipt` | Mgmt, Own | Streams downloadable PDF receipt. **Sec forbidden (403).** |

---

## 6. Staff, Salaries, Domestic Help & Finance (Phase 4)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET` | `/api/v1/staff` | Mgmt (full), Sec (names/shift/type only — **no salary**) | Filter by `staff_type`, `employment_type`, `status`, `q`. |
| `POST` | `/api/v1/staff` | Mgmt | Add staff (7 types, contact, salary if society staff). |
| `GET` | `/api/v1/staff/<id>` | Mgmt (full), Sec (non-financial basics) | Staff detail + assignments + attendance summary. |
| `PATCH` | `/api/v1/staff/<id>` | Mgmt | Update contact numbers, role/type, duty shift, salary. Audited. |
| `POST` | `/api/v1/staff/<id>/assignments` | Mgmt | Assign block/duty. |
| `POST` | `/api/v1/staff/<id>/attendance` | Mgmt, Sec | Mark check-in/out/status. |
| `GET` | `/api/v1/staff/<id>/attendance` | Mgmt, Sec | View attendance log. |
| `POST` | `/api/v1/staff/<id>/salary-payments` | Mgmt | Records immutable salary payment + ledger debit. **Sec forbidden (403).** |
| `GET` | `/api/v1/staff/<id>/salary-payments` | Mgmt | Salary history. **Sec forbidden (403).** |
| `PATCH` | `/api/v1/staff/<id>/status` | Mgmt | Deactivate / reactivate / archive. |
| `DELETE` | `/api/v1/staff/<id>` | Mgmt | Permanent delete **only if zero history**, requires `confirm=true`. |
| `GET` | `/api/v1/domestic-help` | Mgmt, Res (linked), Sec (gate view) | Registered workers + linked flats. |
| `POST` | `/api/v1/domestic-help/<id>/link-flat` | Mgmt, Res (own flat) | Links worker to flat. |
| `POST` | `/api/v1/domestic-help/<id>/logs` | Sec, Mgmt | Records entry/exit log. |
| `GET` | `/api/v1/domestic-help/logs` | Mgmt, Sec, Res (own flat) | Filterable entry/exit history. |
| `GET` | `/api/v1/finance/summary` | Mgmt (full), Res (**totals only for salaries**) | Collections, expenses, salaries total, balance, monthly chart series. **Sec forbidden (403).** |
| `GET` | `/api/v1/finance/ledger` | Mgmt | Immutable ledger entries. **Sec/Res forbidden (403).** |
| `POST` | `/api/v1/finance/adjustments` | Mgmt | Adds adjustment entry referencing original ID + reason. |
| `GET` | `/api/v1/finance/expenses` | Mgmt, Res (category totals/items per policy) | Expenses list. **Sec forbidden (403).** |
| `POST` | `/api/v1/finance/expenses` | Mgmt | Logs expense + ledger debit. |
| `GET` | `/api/v1/finance/export` | Mgmt | CSV export of ledger/summary (UTF-8, formula-injection escaped). |

---

## 7. Parcels, Parking, Services & Security Ops (Phase 5)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET` | `/api/v1/parcels` | Mgmt, Sec, Res (own flat) | Filter by `status`, `flat_id`. OTP hash never returned. |
| `POST` | `/api/v1/parcels` | Sec, Mgmt | Logs arrival, generates OTP (shown in-app to resident notification). |
| `POST` | `/api/v1/parcels/<id>/collect` | Sec, Mgmt | Verifies one-time code, marks collected. Rate-limited. |
| `GET` | `/api/v1/parking/slots` | Mgmt, Sec, Res (own + visitor availability) | All slots with live occupancy status. |
| `POST` | `/api/v1/parking/slots` | Mgmt | Add parking slot. |
| `POST` | `/api/v1/parking/allocations` | Mgmt (resident/visitor), Sec (visitor only) | Partial unique index prevents double allocation. |
| `PATCH` | `/api/v1/parking/allocations/<id>/release` | Mgmt, Sec (visitor) | Releases slot, keeps history. |
| `GET` | `/api/v1/visitors` | Mgmt, Sec, Res (own flat) | Filter by date, flat, active inside. |
| `POST` | `/api/v1/visitors` | Sec | Logs visitor entry. |
| `PATCH` | `/api/v1/visitors/<id>/exit` | Sec | Logs exit timestamp. |
| `GET` | `/api/v1/incidents` | Mgmt, Sec | Security incident log. |
| `POST` | `/api/v1/incidents` | Sec, Mgmt | Report incident. |
| `PATCH` | `/api/v1/incidents/<id>` | Mgmt, Sec (notes) | Update status/notes. |
| `GET` | `/api/v1/services/providers` | Mgmt, Res | Filter by `category`, `q`, `available`. |
| `POST/PATCH` | `/api/v1/services/providers[/<id>]` | Mgmt | Manage directory. |
| `GET` | `/api/v1/services/bookings` | Mgmt (all), Res (own) | Booking history. |
| `POST` | `/api/v1/services/bookings` | Res | Request service booking. |
| `PATCH` | `/api/v1/services/bookings/<id>` | Mgmt (confirm/complete), Res (cancel/rate) | State-checked transitions & rating `1–5`. |

---

## 8. Marketplace, Community Help, Events & Voting (Phase 6)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET/POST` | `/api/v1/marketplace` | Mgmt, Res | Searchable listings with validated photos. |
| `PATCH` | `/api/v1/marketplace/<id>` | Own, Mgmt | Edit or mark sold. |
| `POST` | `/api/v1/marketplace/<id>/report` | Res | Reports listing for moderation. |
| `PATCH` | `/api/v1/marketplace/<id>/moderate` | Mgmt | Hide/restore/remove reported listing. |
| `GET/POST` | `/api/v1/community-help` | Mgmt, Res | Create/browse help requests. |
| `POST` | `/api/v1/community-help/<id>/volunteer` | Res | Volunteer for open request. |
| `PATCH` | `/api/v1/community-help/<id>/status` | Own, Mgmt | Complete/close/moderate. |
| `POST` | `/api/v1/community-help/<id>/report` | Res | Flag request. |
| `GET/POST` | `/api/v1/events` | Mgmt (create), Res (view) | Events list & capacity. |
| `POST` | `/api/v1/events/<id>/register` | Res | DB-locked capacity check. |
| `DELETE` | `/api/v1/events/<id>/register` | Own | Cancel registration. |
| `GET` | `/api/v1/events/<id>/attendees` | Mgmt | Attendee list. |
| `GET/POST` | `/api/v1/polls` | Mgmt (create), Res (view) | Results returned **only after `closes_at`**. |
| `POST` | `/api/v1/polls/<id>/vote` | Res | Inserts `poll_participation` (unique flat) + unlinked `poll_ballots`. Never returns choice mapping. |
| `GET` | `/api/v1/polls/<id>/results` | Mgmt, Res | Available only after poll closes; aggregate option counts only. |

---

## 9. Water Alerts, Analytics, Management 3D & AI (Phase 7)

| Method | Path | Access | Notes |
|---|---|---|---|
| `GET/POST` | `/api/v1/water/tanks` | Mgmt (write), Res/Sec (read alerts) | Tank list + thresholds. |
| `POST` | `/api/v1/water/readings` | Mgmt, Sec (staff readings) | Manual reading (or explicitly flagged `source="simulator"`). |
| `GET` | `/api/v1/water/alerts` | Mgmt, Res, Sec | Active/resolved threshold alerts. |
| `GET` | `/api/v1/analytics/overview` | Mgmt (full), Res (flat/community), Sec (ops only) | Live DB-calculated KPIs (`<= 4` summary cards + activity). |
| `GET` | `/api/v1/management/campus-3d` | Mgmt | DB-driven block geometry + occupancy, permitted resident summaries, parking, facilities, water alerts. |
| `POST` | `/api/v1/ai/chat` | Auth | Tool-scoped chat; rate-limited + usage cap; `503` if unconfigured. |
| `POST` | `/api/v1/ai/actions/<id>/confirm` | Own | Executes user-confirmed pending mutating action. |
| `POST` | `/api/v1/ai/actions/<id>/cancel` | Own | Cancels pending mutating action. |
| `GET` | `/api/v1/ai/usage` | Auth (own), Mgmt (totals) | Remaining quota / usage summary. |
