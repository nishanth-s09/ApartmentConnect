# ApartmentConnect AI — Architecture, Tools & Safety Design

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval. **Implementation Phase:** Phase 7.  
> **UI Surface:** Floating Lavender-accented button opening a slide-over chat panel on desktop/tablet and a **full-screen sheet on phones**.

---

## 1. Core Principles

1. **Provider-Agnostic Interface:** Server-side `LLMProvider` abstraction (`backend/app/modules/ai/provider.py`) supports swapping providers via `.env` (`AI_PROVIDER`, `AI_MODEL`, `AI_API_KEY`). No keys ever touch frontend code.
2. **Permission-Scoped Tools Only (Zero SQL):** The model **never** receives database credentials or writes SQL. It can invoke only whitelisted backend Python tools executing with the logged-in user's exact `current_user` role and ownership checks.
3. **Database-Sourced Figures Only:** All financial totals, occupancy counts, pending dues, and complaint stats come verbatim from SQL query tool outputs — the LLM is forbidden from performing arithmetic on raw rows or fabricating missing metrics. If data is missing, it explicitly says so.
4. **Prompt-Injection Defense:** Text fetched from complaints, notices, marketplace listings, comments, and help requests is wrapped in explicit data delimiters and labeled as **untrusted user content**. Instructions embedded inside user data are ignored.
5. **Human-in-the-Loop Mutations:** Any tool that changes state creates an `ai_pending_actions` record and renders a confirmation card (`Confirm` / `Cancel`) in the chat UI. The backend executes the mutation only after the user explicitly calls `POST /api/v1/ai/actions/<id>/confirm`.
6. **Graceful Unavailability:** If `AI_API_KEY` is absent, quota is exceeded, or the provider times out, the UI displays a clear, calm notice explaining the assistant is temporarily unavailable (with zero fake replies).

---

## 2. Feature Set

| Capability | Description | Roles |
|---|---|---|
| Apartment Q&A | Answers questions about rules, billing due dates, facilities, timings, and notices. | All authenticated |
| Site Navigation Help | Returns deep links to relevant dashboard screens (e.g., `/resident/payments`). | All authenticated |
| Complaint Category Suggestion | Suggests category & priority from description (user can always override before submitting). | Resident, Mgmt |
| Complaint Summaries | Summarizes long complaint timelines and status updates. | Resident (own), Mgmt |
| Recurring-Issue Detection | Clusters recent complaints by block/category to highlight repeated problems. | Management |
| Reminders | Lists upcoming due dates, facility bookings, parcel pickups, and expiring notices. | Resident (own), Mgmt |
| Scoped Search | Natural-language search across notices, directory, own complaints, marketplace. | Role-scoped |
| Management Reports & Finance Summaries | Executive narrative backed strictly by DB-computed finance/occupancy/SLA totals. | Management only |

---

## 3. Whitelisted Tool Registry

| Tool Name | Read / Mutate | Allowed Roles | Backing Domain Service |
|---|:---:|---|---|
| `get_navigation_links` | Read | All | Static role-filtered route map |
| `search_notices` | Read | All | `notices.service.list_notices` |
| `get_my_reminders` | Read | Res, Mgmt | Aggregated dues/bookings/parcels/notices |
| `suggest_complaint_category` | Read | Res, Mgmt | Deterministic enum matcher + LLM hint |
| `search_complaints` | Read | Res (own), Mgmt | `complaints.service.list_complaints` |
| `detect_recurring_complaints` | Read | Mgmt | `analytics.service.recurring_issues` |
| `get_finance_summary` | Read | Mgmt (full), Res (totals only) | `finance.service.get_summary` |
| `get_staff_summary` | Read | Mgmt | `staff.service.get_summary` |
| `get_parking_availability` | Read | All | `parking.service.list_slots` |
| `get_parcel_status` | Read | Res (own), Sec, Mgmt | `parcels.service.list_parcels` |
| `get_water_alerts` | Read | All | `water.service.list_alerts` |
| `search_service_directory` | Read | Res, Mgmt | `services_hub.service.list_providers` |
| `draft_complaint` | **Mutate (Confirm)** | Res | Creates `ai_pending_actions` → `complaints.service.create` |
| `draft_notice` | **Mutate (Confirm)** | Mgmt | Creates `ai_pending_actions` → `notices.service.create` |
| `draft_facility_booking` | **Mutate (Confirm)** | Res | Creates `ai_pending_actions` → `facilities.service.create_booking` |

**Explicitly Forbidden Tool Scopes:**
- `Security` has zero access to finance, salary, payment, invoice, resident admin, or audit tools.
- **No** role has any tool revealing individual poll ballot choices.
- **No** AI tool can permanently delete staff, adjust ledger entries, change user roles, or expose password reset tokens / parcel OTPs in bulk.

---

## 4. Rate Limits, Usage Caps & Cost Protection

| Control | Proposed Default | Status |
|---|---|---|
| Per-user message burst limit | `10` messages / `5 min` | **[DECISION NEEDED]** |
| Per-user daily cap | `40` messages / day | **[DECISION NEEDED]** |
| Society-wide monthly token budget | Configurable `AI_MONTHLY_TOKEN_CAP` in `.env` | **[DECISION NEEDED]** |
| Max input message length | `1,500` characters | Proposed Default |
| Provider timeout | `15` seconds (no silent retry loop) | Proposed Default |
| Logging | `ai_usage_logs` stores token counts, role, status — avoids storing sensitive payment/personal payloads | Confirmed |

---

## 5. Recommended Provider Choice

> **[DECISION NEEDED]** Which LLM provider should we implement first behind `LLMProvider`?  
> - **Option A (Proposed Default):** Google Gemini API (`gemini-2.5-flash` — strong tool calling, low cost, free tier available for testing)  
> - **Option B:** OpenAI API (`gpt-4o-mini`)  
> - **Option C:** Anthropic API (`claude-haiku` / `sonnet`)  
>  
> *No API key should be shared in chat; configure `AI_PROVIDER`, `AI_MODEL`, and `AI_API_KEY` inside `.env` when ready for Phase 7.*
