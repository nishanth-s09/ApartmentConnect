# ApartmentConnect: Master Implementation Prompt

## 0. How you must work
You are a senior full-stack, 3D web and UI/UX engineer. Build ApartmentConnect, a real, database-backed apartment management web app.

- Inspect the workspace first. Then write `docs/` with: architecture, folder structure, ER diagram (Mermaid), API list, auth design, permission matrix, management CRUD design, AI design, 3D scene and animation design, design system, page-by-page UI spec, responsive strategy, roadmap, security checklist, testing checklist and deployment plan. Stop for my approval.
- Build one phase at a time. After each phase run the app, test it in the browser, fix errors, commit to Git, report what passed and failed, and wait for approval.
- Never call a feature complete unless it is implemented and tested. No dead buttons, hardcoded statistics or fake success states. Hide unbuilt modules or label them "Coming in Phase N".
- Demo data comes from a seed script and is clearly marked "Demo data". It is never presented as real.
- Ask me when a requirement is ambiguous or needs a paid service or key.

## 1. Stack
- Frontend: React, Vite, TypeScript, Tailwind CSS, React Router, TanStack Query.
- 3D and motion: Three.js, React Three Fiber, drei. GSAP for 3D camera and scroll; Framer Motion for UI only.
- Backend: Python Flask (blueprints), SQLAlchemy, Alembic, Marshmallow validation, REST under `/api/v1`.
- Database: PostgreSQL.
- Auth: server-side sessions, HttpOnly Secure SameSite cookies, CSRF protection, Argon2 hashing, login rate limiting. Serve frontend and API from the same site.
- Payments: Razorpay test mode, signature-verified and idempotent webhooks.
- AI: server-side LLM API behind a provider interface. Keys only in `.env`; commit `.env.example`.

## 2. Roles and security
Roles: Management, Resident, Security. One login page; the server redirects by role.

- Residents self-register and stay pending until Management approves them.
- The first Management account is created by a CLI command. Management creates other Management and Security accounts.
- Password reset uses expiring single-use tokens. Sessions expire.
- Enforce role and record ownership on every API endpoint. Users cannot change their own role.
- Security never sees finances, salaries, payment details or resident account administration.
- Keep login history, suspicious-login alerts and audit logs. Validate upload type and size; store files privately.
- CCTV is out of scope.

## 3. Data rules
- All counts (residents, staff, occupancy, parking) are calculated from records. Management changes a number by changing the records.
- Capacities and settings are directly editable.
- Money is stored as integer paise. Payments and ledger entries are never edited or deleted; corrections are new adjustment entries with a reason and author.
- Staff: add, view, edit, assign blocks and duties, attendance, salary and payment history, deactivate, archive. Permanent delete only for records with no history, with confirmation.
- Staff types: security, maid, cleaner, maintenance, electrician, plumber, other.

## 3A. Flats, residents and billing
- A flat can have several residents: owner, tenant and family members. Store move-in and move-out dates; move-out removes access but keeps history.
- Each flat has one billing contact: the tenant if rented, otherwise the owner. Management can change this.
- Default maintenance: ₹2,000 per flat per month, due on the 10th, ₹100 one-time late fee. All editable in settings; changes apply to future bills only.

## 3B. Default demo data (seed script, editable, fictional)
- Apartment: Green Meadows Residency. Blocks: A, B, C; 4 floors, 4 flats per floor (48 flats).
- Management: Ananya Rao. Security: Ramesh Kumar. Residents: Priya Sharma (A-101, owner), Arjun Nair (B-202, tenant), Meera Iyer (C-303, owner).
- Staff: Lakshmi (maid), Suresh (electrician), Manju (plumber).
- Facilities: Clubhouse, Gym, Badminton Court. 60 parking slots.
- Use example.com emails, no real phone numbers or documents, and take demo passwords from `.env`.

## 4. Modules (default behaviour)
1. **Registration and login:** register, approve or reject, profile, flat link, password recovery.
2. **Notice board:** categories, priority, expiry, pin, read status.
3. **Complaints:** category, photo, assignment; Open → In progress → Resolved → Closed or Reopened; history.
4. **Escalation:** configurable time limits by priority; scheduled job escalates overdue complaints and notifies Management.
5. **Facility booking:** slots, capacity, approval, cancellation; database constraint and locking prevent overbooking.
6. **Parcels:** Security logs arrival; resident is notified; collection verified by one-time code.
7. **Marketplace:** listings with photos, search, mark sold, report, moderation.
8. **Community help:** request, volunteer, status, report.
9. **Events:** create, register, capacity, attendee list.
10. **Payments:** dues generation, Razorpay, verified status, downloadable receipts, history.
11. **Domestic help:** registered workers, linked flats, entry and exit logs.
12. **Service directory:** providers, category, contact, availability.
13. **Service booking:** request, confirm, complete, cancel, rate.
14. **Voting:** one vote per flat, enforced by a unique constraint; deadline; results after close; voter choices hidden in the UI and reports.
15. **Water alerts:** manual tank readings by staff, thresholds, alerts. Any sensor feed is a labelled simulator.
16. **Parking:** slots, allocation, visitor slots, no double allocation.
17. **Financial transparency:** collections, expenses, salaries (totals only for residents), balance, monthly charts, export.

Every module needs its own screen, API, tables, validation, permissions, search or filters where useful, notifications, and loading, empty and error states, and must work on mobile.

Also: visitor logging and security incident reporting (Security), in-app notifications, settings, analytics.

## 5. ApartmentConnect AI
- Floating button opens a chat panel (full screen on phones).
- Features: apartment Q&A, site navigation help, complaint category suggestion (user can override) and summaries, recurring-issue detection, reminders, search, and reports and financial summaries for Management.
- The model accesses data only through server tools that run with the logged-in user's permissions. It never writes SQL.
- Treat complaint, notice and listing text as untrusted data. Any action that changes data needs user confirmation.
- Figures come from database queries, not model arithmetic. If data is missing, say so.
- Add rate limits, a usage cap and a clear message when the API is unavailable.

## 6. Design system
**Feel:** calm, architectural, premium SaaS.

| Token | Value | Use |
|---|---|---|
| Deep Teal | #183B38 | navigation, primary buttons, headings |
| Warm Ivory | #F7F7F2 | page background |
| Sage | #A9BDAA | accents, fills, 3D landscaping |
| Soft Grey | #E8EAE5 | secondary surfaces, borders |
| Charcoal | #263238 | body text |
| Lavender | #A7A1C8 | sparingly: AI highlights |

- Do not use sage or lavender for text on light backgrounds. Status colours include an icon or label.
- Type: Manrope headings, Inter body. Scale 14, 16, 20, 24, 32, 48 px.
- 8 px spacing grid; radius 10 px controls, 16 px cards; one soft shadow style.
- Glass effect only on the navbar and cards floating over 3D.
- No neon, gaming styling, heavy gradients, cartoon art or crowded dashboards.
- If I attach reference images, take inspiration from their layout, light and depth without copying.

## 7. Pages
**Public home:** navbar; 3D hero with "Your Apartment. One Smart Connection." and the line "Everything your apartment community needs, connected in one place. Experience easier living, smarter management and a better-connected community." with Explore Features and Login buttons; About; 17 features grouped as Living (1, 2, 10, 11), Care and Services (3, 4, 12, 13, 15), Access and Security (6, 16), Community (5, 7, 8, 9, 14), Transparency (17); How It Works; three roles; benefits; login portals; FAQ; contact; footer.

**Login and register:** split screen with a still architectural visual left and a plain form right; form only on small phones.

**Dashboards:** left sidebar on desktop, bottom navigation plus menu on phones. At most 4 summary cards, then actions and recent activity.
- Management: overview, residents, staff, flats and blocks, notices, complaints, finance, facilities, parcels, parking, domestic help, services, community, polls, water, reports, audit logs, settings.
- Resident: welcome banner, flat and profile, notices, complaints, payments, bookings, parcels, marketplace, help, events, services, voting, finance summary, parking, alerts.
- Security: large touch targets for entry and exit, parcels, visitors, attendance, incidents, activity timeline.

## 8. 3D and motion
Build low-poly but refined buildings procedurally in code, so no external model is required. Use instancing for windows and trees.

- **Home:** several blocks, gardens, roads, paths, parking, trees, lamps; soft sunlight and shadows; slow orbit and gentle zoom; swaying trees; clickable blocks with information cards. Public cards show no private data.
- **Management:** orbit, zoom, select Block A, B, C and more, generated from the database. Highlight the block and show flats, occupancy, permitted resident details, parking, facilities and water data. Provide a list view with the same information.
- **3D appears only on the public homepage and the management building view.** Login and other dashboards use light 2D transitions.
- **Performance:** motion is continuous while visible and paused when off-screen or the tab is hidden. Lazy-load scenes, cap pixel ratio, reduce shadows and detail on phones, compress any textures. Offer a pause button, honour reduced-motion, and show a static fallback on weak devices or WebGL failure.
- Targets: about 60 fps on laptops, 30 fps on mid-range Android; page text usable before 3D loads.

## 9. Phases
Finish and demonstrate release 1 before starting anything else.

**Release 1**
1. **1A:** design system, database (including flats and residents), seed data, 3D homepage, auth, three dashboards, resident approval.
2. **1B:** notices, complaints, escalation.
3. **1C:** facility booking, maintenance payments and receipts.

**Later, one at a time after my approval**

4. Staff CRUD, salaries, domestic help, financial dashboard.
5. Parcels, parking, service directory and booking, visitors and incidents.
6. Marketplace, community help, events, voting.
7. Water alerts, AI assistant, management 3D view, analytics, final hardening and deployment.

Security, mobile layout and testing apply to every phase.

**Demo path that must work end to end after 1B:** Priya Sharma raises a complaint, Ananya Rao assigns it to Suresh and resolves it, Priya sees it resolved.

## 10. Testing and delivery
- pytest for APIs and permissions; Playwright for main flows at phone, tablet and desktop widths.
- Verify: role redirects, forbidden API calls, staff CRUD and deactivation, statistics, complaint escalation, double booking, payment verification and duplicate webhooks, receipts, parcel collection, duplicate votes, finance totals, AI permissions, 3D interactions and fallback.
- Deliver a README with setup steps, migrations, seed script, `.env.example`, deployment guide and backup and data-retention notes.

**Start now with section 0: inspect the workspace and write the planning documents. Do not write application code until I approve them.**
