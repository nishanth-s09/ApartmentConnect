# ApartmentConnect — Testing & Verification Checklist

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Tooling:** `pytest` (API, security, permissions, concurrency, DB rules) + **Playwright** across Phone (`390×844`), Tablet (`834×1194`), and Desktop (`1440×900`).

---

## 1. Automated Verification Matrix (Prompt §10)

| # | Area | Test Type | Expected Verified Outcome | Phase |
|---|---|---|---|:---:|
| 1 | Role redirects | pytest + Playwright | Single `/login` redirects Management → `/management`, Resident → `/resident`, Security → `/security`; pending resident blocked with clear message. | 1A |
| 2 | Forbidden API calls | pytest | Security gets `403` on finances/salaries/payments/user-admin/audit; Resident A gets `403`/`404` on Resident B's flat/complaints/bills/files; self role-escalation rejected. | All |
| 3 | Auth & CSRF | pytest | Missing/invalid CSRF rejected; expired/revoked sessions rejected; rate limit triggers `429`; password reset token single-use & expires; login history & suspicious alert recorded. | 1A |
| 4 | Staff CRUD & deactivation | pytest + Playwright | Add, edit phone/role, assign block, log attendance, deactivate, archive; permanent delete **blocked (`409`) with history** and succeeds with `confirm=true` when zero history. | 4 |
| 5 | Live statistics | pytest | Counts (flats, occupied, residents, staff, parking, open complaints) change automatically when records change — zero hardcoded numbers. | 1A+ |
| 6 | Complaint workflow & escalation | pytest + Playwright | **Priya → Ananya → Suresh → Resolved → Priya sees resolved**; photo upload validated & private; APScheduler escalation flags overdue complaint and notifies Management. | 1B |
| 7 | Double booking | pytest (concurrency) | Two simultaneous requests for the same facility slot succeed **at most once** (DB lock/constraint). | 1C |
| 8 | Payment verification & duplicate webhooks | pytest | Invalid HMAC rejected (`400`/`401`); valid test HMAC settles invoice & posts immutable ledger entry; replayed duplicate `event_id` returns `200` idempotently without double-crediting. | 1C |
| 9 | Receipts | pytest + Playwright | Authorized resident & Management download valid PDF receipt matching invoice paise; Security & other residents receive `403`. | 1C |
| 10 | Parcel collection | pytest + Playwright | Security logs parcel, resident receives OTP in-app, wrong OTP rejected & rate-limited, valid OTP marks collected. | 5 |
| 11 | Parking double allocation | pytest (concurrency) | Assigning an already active slot fails via PostgreSQL partial unique index. | 5 |
| 12 | Duplicate votes & secrecy | pytest + Playwright | Second vote from same flat (even different co-resident) rejected; results hidden before `closes_at`; no API/report/export reveals flat→choice mapping. | 6 |
| 13 | Finance totals & immutability | pytest | `UPDATE`/`DELETE` on `ledger_entries` raises DB error; adjustment entry updates live balance with reason/author; Residents see salaries **totals only**; CSV formula chars escaped. | 4 |
| 14 | AI permissions & resilience | pytest + Playwright | Security cannot invoke finance tools via AI; Resident cannot query another flat; mutating action waits for explicit Confirm click; missing API key returns graceful unavailable UI. | 7 |
| 15 | 3D interactions & fallback | Playwright | Public 3D clickable block opens public-only card (zero PII); pause button toggles motion; `prefers-reduced-motion` honoured; WebGL failure shows static fallback; Management 3D & List View display identical DB data. | 1A / 7 |
| 16 | Responsive layout | Playwright | No horizontal overflow, clipped buttons, or trapped scroll at `390×844`, `834×1194`, `1440×900`; Security touch targets `>= 52px`. | All |

---

## 2. Phase Gate Sign-Off Protocol

After every phase, the implementation report must state:
1. Features completed and verified (with screenshots/test counts).
2. Exact `pytest` and Playwright pass/fail totals.
3. Manual browser checks completed (including console/network error check).
4. Any known limitations or deferred items (labeled `"Coming in Phase N"`).
5. Git commit hash containing the phase changes.
