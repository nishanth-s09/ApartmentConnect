# ApartmentConnect — Management CRUD, Staff Lifecycle & Data Rules

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Core Principle:** All counts (residents, staff, occupancy, parking) are calculated dynamically from database records. Management changes a number by adding, editing, linking, deactivating, or archiving real records — never by typing an arbitrary counter. Directly editable values are strictly **capacities and policy settings**.

---

## 1. Staff Administration Lifecycle (Complete CRUD)

Applies to all 7 staff types: `security`, `maid`, `cleaner`, `maintenance`, `electrician`, `plumber`, `other`.  
Distinguishes `employment_type`: `society_staff` (paid by society via salary history/ledger) vs `domestic_help` (linked to resident flats with entry/exit logs).

### Allowed Management Operations
1. **Add Staff (`POST /api/v1/staff`):** Full name, phone/contact number, optional email, `staff_type`, `employment_type`, `duty_shift`, `monthly_salary_paise` (society staff), optional link to a `Security` login account.
2. **View Staff (`GET /api/v1/staff`, `/<id>`):** Search by name/phone, filter by type, employment type, assigned block, and status (`active`, `inactive`, `archived`). Displays assignments, attendance summary, salary history (Mgmt only), and linked flats (domestic help).
3. **Edit Staff (`PATCH /api/v1/staff/<id>`):** Update name, **contact numbers**, email, **staff type / role**, employment type, duty shift, and monthly salary. Every edit writes an `audit_logs` record with `before_state` and `after_state`.
   - *Role sync rule:* If a staff record is linked to a `Security` login user, changing `staff_type` away from `security` prompts Management to confirm whether to deactivate the associated Security login account.
4. **Assign Blocks & Duties (`POST /api/v1/staff/<id>/assignments`):** Assign staff to one or more blocks (`A`, `B`, `C`, etc.) with `duty_description`, `assigned_from`, `assigned_to`.
5. **Attendance (`POST/GET /api/v1/staff/<id>/attendance`):** Record `present`, `absent`, `leave`, `half_day`, check-in/out times, and notes (by Management or Security gate).
6. **Salary & Payment History (`POST/GET /api/v1/staff/<id>/salary-payments`):** Record immutable salary payout for period `YYYY-MM` in integer paise. Automatically creates a linked `ledger_entries` outflow row (`category = 'salary'`). **Never edited or deleted** — corrections use a ledger adjustment entry with reason and author.
7. **Deactivate / Reactivate / Archive (`PATCH /api/v1/staff/<id>/status`):**
   - `inactive`: Removes from active headcount and active duty dropdowns; preserves full history. If linked to a login user, revokes sessions.
   - `archived`: Hidden from default lists (accessible via filter); preserves audit/salary/attendance trail.
8. **Permanent Delete (`DELETE /api/v1/staff/<id>?confirm=true`):**
   - Allowed **ONLY** when the staff record has **zero historical rows** across:
     - `staff_attendance`
     - `staff_salary_payments`
     - `complaints` (`assigned_staff_id`)
     - `domestic_help_logs`
     - `staff_block_assignments` (past/historical)
     - `domestic_help_flat_links` (past/historical)
   - UI requires an explicit typed/checkbox confirmation dialog explaining permanent removal.
   - If any history exists, API returns `409 CONFLICT` with exact dependency counts and suggests **Deactivate** or **Archive** instead.

> **[DECISION NEEDED]** Confirm whether `maid` workers like *Lakshmi* should remain in the unified `staff` table with `employment_type = 'domestic_help'` (recommended — avoids duplicating entry/exit/contact logic and allows seamless reassignment if hired by the society later) or live in a completely separate table.

---

## 2. Flats, Blocks & Multi-Resident Management

- **Blocks & Flats:** Management creates/edits blocks (`A`, `B`, `C`, ...) and flats (`A-101`, floor number, scene coordinates for 3D). Occupancy status (`vacant`, `owner_occupied`, `tenant_occupied`) is derived from active `flat_residencies`.
- **Multiple Residents per Flat:** Supports `owner`, `tenant`, and `family_member` simultaneously.
- **Move-In / Move-Out:** Setting `move_out_date` marks `is_active = false`, revokes the resident's dashboard sessions (if they have no other active flats), removes them from active resident counts, and keeps all historical complaints, invoices, and notices intact.
- **Billing Contact Rule:**
  - Automatically resolves to the active `tenant` if rented (`tenant_occupied`), otherwise the active `owner`.
  - Management can explicitly override `flats.billing_contact_user_id` (audited with reason).

---

## 3. Residents & Accounts Administration

- **Approve / Reject Pending Residents:** Review registration details → choose flat & residency type → Approve (triggers in-app + email notice) OR Reject with required reason.
- **Create Management / Security Accounts:** Dedicated form for creating staff logins (`management` or `security`). Generates password reset/setup email or accepts initial password meeting policy.
- **Deactivate / Archive:** Immediately revokes sessions; zero deletion of users with historical records.

---

## 4. Capacities & Society Settings (Directly Editable)

| Setting | Default Value | Status |
|---|---|---|
| Apartment Name | `Green Meadows Residency` (seed) | Confirmed |
| Default Monthly Maintenance | `200000` paise (₹2,000) | Confirmed |
| Billing Due Day | `10` (10th of month) | Confirmed |
| One-Time Late Fee | `10000` paise (₹100) | Confirmed |
| Late Fee Grace Days | `0` days (applies on day 11) | **[DECISION NEEDED]** |
| Partial Maintenance Payments | Disabled (full invoice settlement only) | **[DECISION NEEDED]** |
| Mid-Month Move-In Pro-Rating | Disabled (full month bill from next cycle) | **[DECISION NEEDED]** |
| Escalation SLA: Low / Medium / High / Urgent | `72h / 48h / 24h / 6h` | **[DECISION NEEDED]** |
| Facility Capacities & Hours | Per facility record (Clubhouse, Gym, Badminton Court) | Confirmed |
| Parking Total Capacity | Derived from `parking_slots` rows (seed: 60 slots) | Confirmed |
| Notice Default Expiry | `30` days (nullable for permanent notices) | **[DECISION NEEDED]** |
| Water Low / Critical Thresholds | `30%` / `15%` per tank | **[DECISION NEEDED]** |
| Allowed Upload Size & Types | Images `5 MB` (`jpg`, `png`, `webp`) | **[DECISION NEEDED]** |

*Important billing rule:* Editing maintenance amount, due day, or late fee applies **strictly to future generated bills** — already generated invoices remain untouched.

---

## 5. Financial Ledger Rules (Append-Only)

- **Expenses (`POST /api/v1/finance/expenses`):** Management logs vendor, category, date, description, integer paise amount → atomically writes `expenses` row + `ledger_entries` outflow row.
- **Adjustments (`POST /api/v1/finance/adjustments`):** To fix any billing, payment, salary, or expense error, Management selects the original `ledger_entries` row, chooses inflow/outflow correction amount in paise, and enters a mandatory `adjustment_reason`. Both original and adjustment entries remain permanently visible with author and timestamp.
- **CSV Exports:** Escapes leading `=`, `+`, `-`, `@` characters to prevent spreadsheet formula injection.

---

## 6. Derived Statistics Formula Sheet

| Statistic | Live Database Calculation |
|---|---|
| Total Flats | `COUNT(flats)` |
| Occupied Flats | `COUNT(DISTINCT flat_id FROM flat_residencies WHERE is_active = TRUE)` |
| Occupancy Rate | `occupied_flats / total_flats * 100` (guarded against division by zero) |
| Active Residents | `COUNT(DISTINCT user_id FROM flat_residencies WHERE is_active = TRUE)` |
| Active Staff | `COUNT(staff WHERE status = 'active' AND employment_type = 'society_staff')` |
| Active Domestic Help | `COUNT(staff WHERE status = 'active' AND employment_type = 'domestic_help')` |
| Open / Escalated Complaints | `COUNT(complaints WHERE status IN ('open','in_progress','reopened'))` |
| Available Parking Slots | `COUNT(parking_slots WHERE is_active = TRUE) - COUNT(parking_allocations WHERE is_active = TRUE)` |
| Current Balance | `SUM(inflow paise) - SUM(outflow paise)` across `ledger_entries` |
