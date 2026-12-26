# ApartmentConnect — Page-by-Page UI Specification

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Global Requirement:** Every module screen implements **loading skeletons, empty states with helpful guidance, recoverable error states with retry, search/filters where useful, and full mobile responsiveness**.

---

## 1. Public Homepage (`/`)

| Section | Content & Behavior |
|---|---|
| **Navbar** (Glass) | Brand mark (*ApartmentConnect*), anchor links (`About`, `Features`, `How It Works`, `Roles`, `FAQ`, `Contact`), `Login` button (collapses to drawer on phone). |
| **3D Hero** | Lazy-loaded interactive procedural apartment campus. Frosted hero overlay with exact title **"Your Apartment. One Smart Connection."**, exact subtitle **"Everything your apartment community needs, connected in one place. Experience easier living, smarter management and a better-connected community."**, **Explore Features** + **Login** buttons, and corner Pause/Resume 3D toggle. Clicking blocks opens public-safe aggregate info cards (zero private data). |
| **About** | Calm architectural overview of ApartmentConnect and community value. |
| **17 Features Grouped** | Clean architectural cards grouped strictly as: **Living** (`1, 2, 10, 11`: Registration/Login, Notice Board, Payments, Domestic Help) · **Care & Services** (`3, 4, 12, 13, 15`: Complaints, Escalation, Service Directory, Service Booking, Water Alerts) · **Access & Security** (`6, 16`: Parcels, Parking) · **Community** (`5, 7, 8, 9, 14`: Facility Booking, Marketplace, Community Help, Events, Voting) · **Transparency** (`17`: Financial Transparency). |
| **How It Works** | 3–4 simple steps (Register → Management Approves → Connect & Manage → Track Transparently). |
| **Three Roles** | Clear cards for Management, Residents, and Security summarizing boundaries & benefits. |
| **Benefits** | Calm metrics-free value points (audit trails, paperless receipts, real-time gate logs, privacy). |
| **Login Portals** | Single clear portal CTA directing to `/login` (explaining server-side redirect by role) + Resident registration CTA (`/register`). |
| **FAQ** | Accessible accordion answering approvals, billing, security boundaries, privacy, voting secrecy, payments. |
| **Contact** | Validated inquiry form posting to `/api/v1/public/contact` with clear success/error feedback. |
| **Footer** | Navigation links, privacy/security notice, subtle `"Demo data"` note for *Green Meadows Residency*. |

---

## 2. Authentication Pages (Split Screen)

- **Layout:** Desktop/tablet split screen — calm **static architectural visual** (Deep Teal + Warm Ivory illustration/render, **not live 3D**) on the left; clean plain form on the right. Small phones show **form only**.
- **Pages:**
  - `/login` — Single login form (email, password, show/hide toggle, Forgot password link, Register link). Server redirects to `/management`, `/resident`, or `/security`.
  - `/register` — Resident self-registration (full name, email, phone, password, optional preferred flat note). Clearly states account remains pending until Management approval.
  - `/forgot-password` — Email input; always displays generic confirmation message.
  - `/reset-password?token=...` — New password + confirm form; enforces policy.

---

## 3. Shared Dashboard Shell

- **Desktop (`>= 1024px`):** Fixed collapsible left sidebar (`240px`, Deep Teal accents on clean Warm Ivory/White surface), calm top bar (page title, notification bell drawer, profile chip, Demo data indicator if active), main content max-width `1280px`.
- **Mobile (`< 1024px`):** Clean bottom navigation bar (4 core primary actions + `More` drawer containing full role navigation).
- **Overview Pattern:** At most **4 summary KPI cards**, followed by quick **Actions** and **Recent Activity** feed.
- **Floating AI Button (Phase 7):** Subtle Lavender-bordered FAB bottom-right (positioned cleanly above bottom nav on phones); opens slide-over panel on desktop / full-screen sheet on phones.

---

## 4. Management Dashboard (18 Views — `/management/*`)

| View | Route | Phase | Key Elements |
|---|---|:---:|---|
| Overview | `/management` | 1A | Max 4 KPIs (Occupied Flats, Pending Approvals, Open Complaints, Collections/Month), Quick Actions, Recent Activity |
| Residents | `/management/residents` | 1A | Pending Approval Queue (Approve + link flat / Reject + reason), Active/Moved-out Residents, Create Mgmt/Sec Account |
| Flats & Blocks | `/management/flats` | 1A | Block tabs, flat grid/table, multi-resident list, move-in/move-out dates, billing contact override |
| Notices | `/management/notices` | 1B | Create/edit/pin/expire notices, category/priority filters, read-count stats |
| Complaints | `/management/complaints` | 1B | Filter queue (incl. Escalated), detail drawer, photo preview (private stream), assign staff, status transitions, timeline |
| Facilities | `/management/facilities` | 1C | Facility capacity/hours CRUD, booking approval queue, calendar/slot view |
| Finance | `/management/finance` | 1C/4 | Invoices & dues generation (1C); expenses, salary payouts, ledger adjustments, monthly charts, CSV export (4) |
| Staff | `/management/staff` | 4 | Full CRUD (7 types, contact, role), block/duty assignments, attendance, salary history, deactivate/archive, guarded permanent delete |
| Domestic Help | `/management/domestic-help` | 4 | Worker list, linked flats, entry/exit log viewer |
| Parcels | `/management/parcels` | 5 | Read/override log of arrived/collected parcels |
| Parking | `/management/parking` | 5 | Slot matrix (60+ slots), resident/visitor allocation, release history |
| Services | `/management/services` | 5 | Provider directory CRUD + service booking management |
| Community | `/management/community` | 6 | Marketplace & community help moderation queue + Events CRUD & attendee lists |
| Polls | `/management/polls` | 6 | Create/close polls, participation count (`X/48 flats`), aggregate results **only after close** (zero voter mapping) |
| Water | `/management/water` | 7 | Tanks & thresholds CRUD, manual readings (`simulator` badge if simulated), alerts |
| Building 3D | `/management/building-3d` | 7 | DB-driven interactive 3D campus + block highlight drawer + accessible List View toggle + Pause button |
| Reports | `/management/reports` | 7 | Occupancy, SLA/escalation, finance & ops analytics + CSV export |
| Audit Logs | `/management/audit-logs` | 1A | Immutable audit trail + login history + suspicious-login alerts |
| Settings | `/management/settings` | 1A | Apartment name, maintenance paise, due day, late fee, escalation SLAs, capacities, contact inquiries |

---

## 5. Resident Dashboard (15 Views — `/resident/*`)

| View | Route | Phase | Key Elements |
|---|---|:---:|---|
| Welcome Banner / Home | `/resident` | 1A | Calm welcome greeting + flat tag, max 4 KPIs (Dues, Open Complaints, Parcels Waiting, Upcoming Bookings), Quick Actions, Recent Activity |
| Flat & Profile | `/resident/profile` | 1A | Flat details, co-residents, billing contact indicator, profile edit, password change |
| Notices | `/resident/notices` | 1B | Pinned first, priority/category filter, mark-as-read |
| Complaints | `/resident/complaints` | 1B | Submit w/ private photo upload + AI category suggestion (Phase 7), timeline, close/reopen |
| Payments | `/resident/payments` | 1C | Active dues, Razorpay Test Mode checkout (or honest unconfigured state), history, PDF receipts |
| Bookings | `/resident/bookings` | 1C | Facility slot picker, status tracker, cancel |
| Parcels | `/resident/parcels` | 5 | Waiting parcels + one-time pickup code (OTP) display |
| Marketplace | `/resident/marketplace` | 6 | Searchable listings, post w/ photos, mark sold, report |
| Help | `/resident/help` | 6 | Community help requests, volunteer button, status, report |
| Events | `/resident/events` | 6 | Upcoming events, register/cancel, capacity bar |
| Services | `/resident/services` | 5 | Provider directory, request booking, cancel, rate (`1–5`) |
| Voting | `/resident/voting` | 6 | Active polls (1 vote per flat), results visible only after deadline |
| Finance Summary | `/resident/finance` | 4 | Collections, expenses, **salaries total only**, monthly charts |
| Parking | `/resident/parking` | 5 | Assigned flat slot(s) + live visitor slot availability |
| Alerts | `/resident/alerts` | 7 | Water tank alerts + in-app notification inbox |

---

## 6. Security Dashboard (6 Views — `/security/*`)

Designed for fast **gatehouse tablet/phone operation** with **large touch targets (`min-height: 52px`)**, high contrast, and **zero finance/admin clutter**.

| View | Route | Phase | Key Elements |
|---|---|:---:|---|
| Entry & Exit | `/security` | 1A/4/5 | Big touch buttons for rapid Visitor / Domestic Help check-in & check-out, max 4 live counts (Visitors Inside, Parcels Waiting, Active Help, Open Incidents) |
| Parcels | `/security/parcels` | 5 | Log arrival (select flat + courier), OTP entry keypad to verify collection |
| Visitors | `/security/visitors` | 5 | Fast visitor log form, active inside list, one-tap Exit button |
| Attendance | `/security/attendance` | 4 | Staff & domestic help check-in/out list (names/shifts only — **no salaries**) |
| Incidents | `/security/incidents` | 5 | Report security incident with severity badge, location, description |
| Activity Timeline | `/security/activity` | 1A | Chronological feed of gate events, parcels, visitors, help logs, incidents |
