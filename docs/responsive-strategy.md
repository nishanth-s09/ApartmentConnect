# ApartmentConnect — Responsive & Mobile Strategy

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Rule:** Every phase and every module must work cleanly across phone, tablet, and desktop widths — verified via Playwright at all three breakpoints.

---

## 1. Breakpoints (Tailwind Standard + Verification Targets)

| Tier | Width Range | Playwright Test Viewport | Layout Mode |
|---|---|---|---|
| **Phone** | `320px – 767px` | `390 × 844` | Single column, bottom navigation + `More` drawer, form-only Auth, full-screen AI chat sheet, stacked cards instead of wide tables |
| **Tablet** | `768px – 1023px` | `834 × 1194` | 2-column grids, collapsible rail/drawer sidebar, touch-optimized Security gate controls |
| **Desktop** | `>= 1024px` | `1440 × 900` | Fixed `240px` left sidebar, 4-card KPI row, data tables with horizontal safety, slide-over AI panel |

---

## 2. Navigation Adaptation

- **Public Navbar:** Full links on `>= 1024px`; compact brand + `Login` + hamburger drawer on phone/tablet.
- **Dashboards:**
  - *Desktop:* Persistent left sidebar with clear active Deep Teal indicator.
  - *Phone:* Sticky bottom bar with **4 role-priority tabs** + `Menu` button opening the complete categorized drawer:
    - **Management:** Overview, Complaints, Residents, Staff, Menu
    - **Resident:** Home, Complaints, Payments, Parcels (Notices pre-Phase 5), Menu
    - **Security:** Gate, Visitors, Parcels, Incidents, Menu

---

## 3. Data Tables & Forms on Small Screens

- Tables automatically transform into **clean vertical summary cards** (or controlled horizontal scroll with sticky first column where comparison requires columns, e.g., finance ledger).
- Forms use single-column stacking below `768px`, `16px` input font size minimum (prevents iOS Safari auto-zoom), and proper `inputMode` (`numeric` for paise/OTP, `tel` for phone, `email` for email).
- Destructive and primary actions use full-width bottom-pinned buttons inside mobile sheets.

---

## 4. Security Gate Touch Targets

- Gatehouse workflows (tablet & phone) enforce `>= 52px × 52px` primary buttons, `>= 12px` spacing between adjacent taps, clear confirmation feedback, and minimal typing (flat picker search + big status badges).

---

## 5. 3D Responsiveness & Accessibility

- **Public Homepage:** On phones, hero headline & buttons stack cleanly over/above the compact 3D canvas (`min-h-[360px]`) so scrolling the page never traps touch gestures inside OrbitControls (`touch-action: pan-y` strategy or explicit interact toggle).
- **Management 3D:** Below `768px`, defaults cleanly to **List View** with a one-tap switch to **3D View** so mid-range phones remain crisp and fast.
- **Reduced Motion & Weak Devices:** Honors `prefers-reduced-motion: reduce`, lowers DPR/shadows/tree instances automatically, pauses on off-screen/hidden tab, and falls back to the static architectural SVG/PNG illustration.
