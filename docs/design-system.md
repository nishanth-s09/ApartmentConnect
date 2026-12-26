# ApartmentConnect — Design System

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Direction:** Calm, architectural, premium SaaS — warm light surfaces, restrained deep teal structure, generous whitespace, zero clutter.

---

## 1. Color Tokens

| Token Name | CSS Variable | Hex | Usage | Text-on-Light Rule |
|---|---|---|---|---|
| **Deep Teal** | `--color-deep-teal` | `#183B38` | Navigation, primary buttons, headings, key icons | ✅ Primary high-contrast (`~12.1:1` on `#F7F7F2`) |
| **Warm Ivory** | `--color-warm-ivory` | `#F7F7F2` | Primary page canvas background | Surface |
| **Sage** | `--color-sage` | `#A9BDAA` | Decorative accents, active fills, chips bg, 3D landscaping | ❌ **NEVER use as text on light backgrounds** |
| **Soft Grey** | `--color-soft-grey` | `#E8EAE5` | Secondary surfaces, card borders, subtle dividers | Surface / border |
| **Charcoal** | `--color-charcoal` | `#263238` | Body text, form values, table content | ✅ High contrast (`~11.8:1` on `#F7F7F2`) |
| **Lavender** | `--color-lavender` | `#A7A1C8` | **Sparingly:** AI assistant button & highlight accents | ❌ **NEVER use as text on light backgrounds** |

### Supporting Neutral & Semantic Status Tokens
Every status color **must** be paired with a text label and/or Lucide icon (never color alone).

| Role | Surface Fill | Icon / Border / Text (AA Contrast Verified) |
|---|---|---|
| Success (Resolved, Paid, Approved) | `#E6F1EA` | `#1F5C3A` + CheckCircle icon |
| Warning (Pending, Expiring, Low Water) | `#F9F0DC` | `#7A4F08` + AlertTriangle icon |
| Danger (Escalated, Overdue, Critical, Rejected) | `#F9E4E4` | `#8A2626` + AlertOctagon icon |
| Info (In Progress, Demo Data) | `#E6EDF2` | `#244C66` + Info icon |
| AI Accent (Floating Button / AI Card Edge) | `#F0EEF8` | `#463F6E` text on `#F0EEF8` (with `#A7A1C8` border/glow-free fill) |
| White Card Surface | `#FFFFFF` | `#E8EAE5` 1 px border |
| Muted Body Text | — | `#526066` (meets WCAG AA `>= 5.7:1` on `#F7F7F2`) |

---

## 2. Typography

- **Headings:** `Manrope` (`600`, `700`, tight tracking `-0.02em` on large sizes)
- **Body / UI Controls:** `Inter` (`400`, `500`, `600`, `tabular-nums` for currency/counts/tables)
- **Strict Type Scale:**

| Token | Size | Line Height | Typical Use |
|---|---:|---:|---|
| `text-sm` | `14px` | `1.5` | Secondary labels, badges, captions, table cells |
| `text-base` | `16px` | `1.6` | Primary body text, inputs, buttons |
| `text-lg` | `20px` | `1.4` | Card titles, sub-sections |
| `text-xl` | `24px` | `1.3` | Dashboard page headings, modal titles |
| `text-2xl` | `32px` | `1.2` | Public section headings |
| `text-hero` | `48px` *(scales cleanly to `32–36px` on phones)* | `1.1` | Public homepage 3D hero headline |

---

## 3. Spacing, Radii, Elevation & Glass Rules

- **Spacing Grid:** Strict `8px` base unit (`8, 16, 24, 32, 48, 64, 96 px`; tight `4px` only inside micro badges/icon gaps).
- **Border Radius:**
  - Controls (buttons, inputs, selects, tabs, chips): `10px` (`rounded-[10px]`)
  - Cards, panels, modals, sheets: `16px` (`rounded-[16px]`)
  - Badges / pill toggles: `9999px`
- **Single Soft Shadow Style:**
  - `--shadow-soft: 0 8px 24px -8px rgba(24, 59, 56, 0.08), 0 1px 2px rgba(24, 59, 56, 0.04);`
  - No heavy drop shadows, neon glows, or stacked dramatic elevations.
- **Glassmorphism Restriction (Strict):**
  - Allowed **only** on:
    1. Sticky top navbar (`bg-[#F7F7F2]/80 backdrop-blur-md border-b border-[#E8EAE5]/70`)
    2. Floating cards over 3D scenes (`bg-[#F7F7F2]/85 backdrop-blur-md border border-white/60`)
  - All dashboard panels, tables, and forms use clean opaque surfaces (`#FFFFFF` / `#F7F7F2` / `#E8EAE5`).

---

## 4. Core Component Rules

- **Buttons:**
  - *Primary:* Solid Deep Teal `#183B38`, Warm Ivory text `#F7F7F2`, `10px` radius, `min-h-[44px]` (`min-h-[52px]` for Security gate actions).
  - *Secondary:* Transparent/white with `#183B38` border & text.
  - *Ghost:* Charcoal text, Soft Grey hover.
  - *Destructive:* Deep red `#8A2626` (permanent delete only with confirmation dialog).
- **Summary Cards (Dashboard Rule):** Maximum **4 summary KPI cards** per dashboard overview; clean metric in `tabular-nums`, concise label, live DB caption (never hardcoded).
- **Demo Data Badge:** Subtle pill (`Info` style) labeled `"Demo data"` displayed whenever viewing seeded `is_demo` records.
- **Coming Soon Label:** Unbuilt future-phase modules either stay hidden from primary actions or appear cleanly disabled with `"Coming in Phase N"` (zero dead buttons).
- **Motion (Framer Motion — 2D UI Only):** Fast, quiet fades and `8px` vertical slides (`150–240ms`, ease-out), completely suppressed under `prefers-reduced-motion`.
- **Forbidden Aesthetics:** No neon, no gaming accents, no heavy gradients, no cartoon illustrations, no overly dense multi-column widgets.

> **Reference Images Note:** No reference images were attached yet; if you share architectural inspiration screenshots later, we will adapt their light, spacing, and depth cues without copying layouts.
