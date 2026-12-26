# ApartmentConnect — Database ER Diagram & Data Rules

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Database:** PostgreSQL. All money stored as `BIGINT` integer paise (`100` paise = ₹1). All timestamps stored as `TIMESTAMPTZ` (UTC). Demo rows carry `is_demo BOOLEAN DEFAULT FALSE`.

---

## 1. Core Entities, Auth, Flats & Staff (Phases 1A & 4)

```mermaid
erDiagram
    SOCIETY_SETTINGS {
        uuid id PK
        string apartment_name
        int default_maintenance_paise
        int due_day_of_month
        int late_fee_paise
        int late_fee_grace_days
        int escalation_low_hours
        int escalation_medium_hours
        int escalation_high_hours
        int escalation_urgent_hours
        int parking_capacity
        jsonb ai_config
        timestamptz updated_at
        uuid updated_by FK
    }

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        string phone
        string role "management | resident | security"
        string status "pending | active | rejected | deactivated | archived"
        string rejection_reason
        timestamptz approved_at
        uuid approved_by FK
        timestamptz last_login_at
        boolean is_demo
        timestamptz created_at
        timestamptz updated_at
    }

    USER_SESSIONS {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        string csrf_token_hash
        string ip_address
        string user_agent
        timestamptz expires_at
        timestamptz revoked_at
        timestamptz created_at
    }

    PASSWORD_RESET_TOKENS {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        timestamptz expires_at
        timestamptz used_at
        timestamptz created_at
    }

    LOGIN_HISTORY {
        uuid id PK
        uuid user_id FK
        string email_attempted
        boolean success
        string failure_reason
        string ip_address
        string user_agent
        boolean is_suspicious
        string suspicious_reason
        timestamptz created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid actor_id FK
        string actor_role
        string action
        string entity_type
        uuid entity_id
        jsonb before_state
        jsonb after_state
        string reason
        string ip_address
        timestamptz created_at
    }

    BLOCKS {
        uuid id PK
        string code UK "A, B, C..."
        string name
        int floor_count
        int flats_per_floor
        jsonb scene_metadata "x, z, color_tint, rotation"
        boolean is_demo
        timestamptz created_at
    }

    FLATS {
        uuid id PK
        uuid block_id FK
        int floor_number
        string flat_number UK "A-101, B-202..."
        string occupancy_status "vacant | owner_occupied | tenant_occupied"
        uuid billing_contact_user_id FK "nullable override"
        boolean is_demo
        timestamptz created_at
    }

    FLAT_RESIDENCIES {
        uuid id PK
        uuid flat_id FK
        uuid user_id FK
        string residency_type "owner | tenant | family_member"
        boolean is_billing_contact
        date move_in_date
        date move_out_date "nullable; set on move-out"
        boolean is_active
        timestamptz created_at
    }

    STAFF {
        uuid id PK
        uuid user_id FK "nullable (linked if Security login)"
        string full_name
        string phone
        string email
        string staff_type "security | maid | cleaner | maintenance | electrician | plumber | other"
        string employment_type "society_staff | domestic_help"
        int monthly_salary_paise
        string duty_shift
        string status "active | inactive | archived"
        boolean is_demo
        timestamptz created_at
        timestamptz updated_at
    }

    STAFF_BLOCK_ASSIGNMENTS {
        uuid id PK
        uuid staff_id FK
        uuid block_id FK
        string duty_description
        date assigned_from
        date assigned_to
        boolean is_active
    }

    STAFF_ATTENDANCE {
        uuid id PK
        uuid staff_id FK
        date attendance_date
        timestamptz check_in_at
        timestamptz check_out_at
        string status "present | absent | leave | half_day"
        uuid recorded_by FK
        string notes
    }

    STAFF_SALARY_PAYMENTS {
        uuid id PK
        uuid staff_id FK
        uuid ledger_entry_id FK
        string salary_period "YYYY-MM"
        int amount_paise
        date paid_on
        string payment_method
        string reference_note
        uuid recorded_by FK
        timestamptz created_at
    }

    DOMESTIC_HELP_FLAT_LINKS {
        uuid id PK
        uuid staff_id FK
        uuid flat_id FK
        string task_description
        date start_date
        date end_date
        boolean is_active
    }

    DOMESTIC_HELP_LOGS {
        uuid id PK
        uuid staff_id FK
        uuid flat_id FK
        timestamptz entry_at
        timestamptz exit_at
        uuid logged_by_user_id FK
        string notes
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        string type
        string title
        string body
        string link_url
        boolean is_read
        timestamptz created_at
    }

    PRIVATE_FILES {
        uuid id PK
        string storage_key UK
        string original_name
        string mime_type
        int size_bytes
        string entity_type
        uuid entity_id
        uuid uploaded_by FK
        timestamptz created_at
    }

    USERS ||--o{ USER_SESSIONS : has
    USERS ||--o{ PASSWORD_RESET_TOKENS : requests
    USERS ||--o{ LOGIN_HISTORY : logs
    USERS ||--o{ AUDIT_LOGS : performs
    USERS ||--o{ NOTIFICATIONS : receives
    BLOCKS ||--o{ FLATS : contains
    FLATS ||--o{ FLAT_RESIDENCIES : houses
    USERS ||--o{ FLAT_RESIDENCIES : occupies
    FLATS ||--o| USERS : billing_contact
    USERS ||--o| STAFF : optional_login
    STAFF ||--o{ STAFF_BLOCK_ASSIGNMENTS : assigned
    BLOCKS ||--o{ STAFF_BLOCK_ASSIGNMENTS : covered_by
    STAFF ||--o{ STAFF_ATTENDANCE : tracks
    STAFF ||--o{ STAFF_SALARY_PAYMENTS : paid
    STAFF ||--o{ DOMESTIC_HELP_FLAT_LINKS : serves
    FLATS ||--o{ DOMESTIC_HELP_FLAT_LINKS : links
    STAFF ||--o{ DOMESTIC_HELP_LOGS : logs_entry
    FLATS ||--o{ DOMESTIC_HELP_LOGS : visited
```

---

## 2. Notices, Complaints, Facilities & Immutable Finance (Phases 1B, 1C, 4)

```mermaid
erDiagram
    NOTICES {
        uuid id PK
        string title
        text content
        string category
        string priority "low | normal | high | urgent"
        boolean is_pinned
        timestamptz expires_at
        boolean is_active
        uuid created_by FK
        boolean is_demo
        timestamptz created_at
    }

    NOTICE_READS {
        uuid notice_id PK
        uuid user_id PK
        timestamptz read_at
    }

    COMPLAINTS {
        uuid id PK
        uuid flat_id FK
        uuid created_by FK
        uuid assigned_staff_id FK
        string title
        text description
        string category
        string priority "low | medium | high | urgent"
        string status "open | in_progress | resolved | closed | reopened"
        boolean is_escalated
        timestamptz escalated_at
        timestamptz sla_due_at
        timestamptz resolved_at
        boolean is_demo
        timestamptz created_at
        timestamptz updated_at
    }

    COMPLAINT_HISTORY {
        uuid id PK
        uuid complaint_id FK
        uuid actor_id FK
        string event_type "created | status_change | assigned | escalated | comment | photo_added"
        string from_value
        string to_value
        text note
        timestamptz created_at
    }

    FACILITIES {
        uuid id PK
        string name UK "Clubhouse, Gym, Badminton Court"
        text description
        int max_capacity
        int slot_duration_minutes
        time open_time
        time close_time
        boolean requires_approval
        boolean is_active
        boolean is_demo
    }

    FACILITY_BOOKINGS {
        uuid id PK
        uuid facility_id FK
        uuid flat_id FK
        uuid requested_by FK
        date booking_date
        time start_time
        time end_time
        int guest_count
        string status "pending | approved | rejected | cancelled | completed"
        uuid decided_by FK
        string purpose
        timestamptz created_at
    }

    MAINTENANCE_INVOICES {
        uuid id PK
        uuid flat_id FK
        uuid billed_user_id FK
        string billing_period "YYYY-MM"
        int base_amount_paise
        int late_fee_paise
        int total_amount_paise
        date due_date
        string status "unpaid | paid | waived"
        boolean late_fee_applied
        timestamptz paid_at
        boolean is_demo
        timestamptz created_at
    }

    PAYMENTS {
        uuid id PK
        uuid invoice_id FK
        uuid flat_id FK
        uuid payer_user_id FK
        int amount_paise "IMMUTABLE"
        string currency "INR"
        string provider "razorpay_test"
        string razorpay_order_id UK
        string razorpay_payment_id UK
        string status "created | verified | failed | refunded"
        string receipt_number UK
        uuid receipt_file_id FK
        timestamptz verified_at
        timestamptz created_at
    }

    WEBHOOK_EVENTS {
        uuid id PK
        string provider
        string event_id UK "Idempotency key"
        string event_type
        jsonb payload
        boolean signature_valid
        timestamptz processed_at
        timestamptz created_at
    }

    LEDGER_ENTRIES {
        uuid id PK
        string entry_type "credit | debit | adjustment"
        string category "maintenance | late_fee | salary | utility | repair | vendor | other"
        int amount_paise "IMMUTABLE positive integer"
        string direction "inflow | outflow"
        text description
        uuid reference_payment_id FK
        uuid reference_staff_salary_id FK
        uuid adjusted_entry_id FK "points to original if adjustment"
        text adjustment_reason "required if adjustment"
        uuid recorded_by FK
        date entry_date
        boolean is_demo
        timestamptz created_at
    }

    EXPENSES {
        uuid id PK
        uuid ledger_entry_id FK
        string category
        string vendor_name
        int amount_paise
        date expense_date
        text description
        uuid recorded_by FK
        timestamptz created_at
    }

    NOTICES ||--o{ NOTICE_READS : tracked_by
    COMPLAINTS ||--o{ COMPLAINT_HISTORY : logs
    FACILITIES ||--o{ FACILITY_BOOKINGS : reserves
    MAINTENANCE_INVOICES ||--o{ PAYMENTS : settles
    PAYMENTS ||--o| LEDGER_ENTRIES : posts
    LEDGER_ENTRIES ||--o| LEDGER_ENTRIES : adjusted_by
    EXPENSES ||--o| LEDGER_ENTRIES : posts
```

---

## 3. Operations, Community, Water & AI (Phases 5, 6, 7)

```mermaid
erDiagram
    PARCELS {
        uuid id PK
        uuid flat_id FK
        uuid recipient_user_id FK
        string courier_name
        string tracking_ref
        string description
        string otp_hash
        timestamptz otp_expires_at
        string status "arrived | collected | returned"
        uuid logged_by_user_id FK
        timestamptz arrived_at
        timestamptz collected_at
    }

    PARKING_SLOTS {
        uuid id PK
        string slot_code UK "P-001..P-060"
        uuid block_id FK
        string slot_type "resident | visitor | reserved"
        boolean is_active
        boolean is_demo
    }

    PARKING_ALLOCATIONS {
        uuid id PK
        uuid slot_id FK
        uuid flat_id FK
        string vehicle_number
        string vehicle_type "car | two_wheeler"
        string visitor_name
        date start_date
        date end_date
        boolean is_active
        uuid allocated_by FK
        timestamptz created_at
    }

    VISITORS {
        uuid id PK
        uuid flat_id FK
        string visitor_name
        string phone
        string purpose
        string vehicle_number
        timestamptz entry_at
        timestamptz exit_at
        uuid logged_by_user_id FK
    }

    SECURITY_INCIDENTS {
        uuid id PK
        string title
        text description
        string severity "low | medium | high | critical"
        string location
        string status "reported | reviewing | resolved"
        uuid reported_by_user_id FK
        timestamptz occurred_at
        timestamptz created_at
    }

    SERVICE_PROVIDERS {
        uuid id PK
        string name
        string category
        string phone
        text availability
        text description
        boolean is_active
        boolean is_demo
    }

    SERVICE_BOOKINGS {
        uuid id PK
        uuid provider_id FK
        uuid flat_id FK
        uuid requested_by FK
        date preferred_date
        string preferred_slot
        text notes
        string status "requested | confirmed | completed | cancelled"
        int rating "1..5 nullable"
        text review_note
        timestamptz created_at
    }

    MARKETPLACE_LISTINGS {
        uuid id PK
        uuid seller_user_id FK
        uuid flat_id FK
        string title
        text description
        string category
        int price_paise
        string status "active | sold | hidden | removed"
        boolean is_demo
        timestamptz created_at
    }

    MARKETPLACE_REPORTS {
        uuid id PK
        uuid listing_id FK
        uuid reporter_user_id FK
        text reason
        string status "open | reviewed | dismissed | action_taken"
        uuid moderated_by FK
        timestamptz created_at
    }

    COMMUNITY_HELP_REQUESTS {
        uuid id PK
        uuid requester_user_id FK
        uuid flat_id FK
        string title
        text description
        string category
        string status "open | in_progress | completed | closed | hidden"
        uuid volunteer_user_id FK
        timestamptz created_at
    }

    COMMUNITY_HELP_REPORTS {
        uuid id PK
        uuid help_request_id FK
        uuid reporter_user_id FK
        text reason
        string status "open | reviewed | dismissed | action_taken"
        timestamptz created_at
    }

    EVENTS {
        uuid id PK
        string title
        text description
        string location
        timestamptz starts_at
        timestamptz ends_at
        int max_capacity
        uuid created_by FK
        string status "upcoming | cancelled | completed"
        boolean is_demo
        timestamptz created_at
    }

    EVENT_REGISTRATIONS {
        uuid id PK
        uuid event_id FK
        uuid user_id FK
        uuid flat_id FK
        int guest_count
        string status "registered | cancelled"
        timestamptz created_at
    }

    POLLS {
        uuid id PK
        string title
        text description
        timestamptz opens_at
        timestamptz closes_at
        string status "draft | active | closed"
        uuid created_by FK
        timestamptz created_at
    }

    POLL_OPTIONS {
        uuid id PK
        uuid poll_id FK
        string option_text
        int sort_order
    }

    POLL_PARTICIPATION {
        uuid poll_id PK
        uuid flat_id PK
        timestamptz voted_at
    }

    POLL_BALLOTS {
        uuid id PK
        uuid poll_id FK
        uuid option_id FK
    }

    WATER_TANKS {
        uuid id PK
        string name
        uuid block_id FK
        int capacity_liters
        int low_threshold_percent
        int critical_threshold_percent
        boolean is_active
        boolean is_demo
    }

    WATER_READINGS {
        uuid id PK
        uuid tank_id FK
        int level_percent
        string source "manual | simulator"
        uuid recorded_by FK
        string notes
        timestamptz recorded_at
    }

    WATER_ALERTS {
        uuid id PK
        uuid tank_id FK
        uuid reading_id FK
        string severity "low | critical"
        string message
        boolean is_resolved
        timestamptz resolved_at
        timestamptz created_at
    }

    CONTACT_INQUIRIES {
        uuid id PK
        string name
        string email
        string subject
        text message
        string status "new | read | resolved"
        timestamptz created_at
    }

    AI_USAGE_LOGS {
        uuid id PK
        uuid user_id FK
        string role
        string model_name
        int prompt_tokens
        int completion_tokens
        string status "success | rate_limited | unavailable | error"
        timestamptz created_at
    }

    AI_PENDING_ACTIONS {
        uuid id PK
        uuid user_id FK
        string tool_name
        jsonb payload
        string summary
        string status "pending_confirmation | confirmed | cancelled | expired"
        timestamptz expires_at
        timestamptz created_at
    }

    PARKING_SLOTS ||--o{ PARKING_ALLOCATIONS : assigned
    SERVICE_PROVIDERS ||--o{ SERVICE_BOOKINGS : fulfills
    MARKETPLACE_LISTINGS ||--o{ MARKETPLACE_REPORTS : flagged
    COMMUNITY_HELP_REQUESTS ||--o{ COMMUNITY_HELP_REPORTS : flagged
    EVENTS ||--o{ EVENT_REGISTRATIONS : has
    POLLS ||--o{ POLL_OPTIONS : offers
    POLLS ||--o{ POLL_PARTICIPATION : tracks_flat
    POLLS ||--o{ POLL_BALLOTS : counts_anonymous
    POLL_OPTIONS ||--o{ POLL_BALLOTS : receives
    WATER_TANKS ||--o{ WATER_READINGS : measures
    WATER_TANKS ||--o{ WATER_ALERTS : triggers
```

---

## 4. Critical PostgreSQL Constraints & Triggers

| Table | Constraint / Trigger | Purpose |
|---|---|---|
| `maintenance_invoices` | `UNIQUE (flat_id, billing_period)` | Prevents duplicate monthly dues generation. |
| `payments` | `UNIQUE (razorpay_payment_id)` + `BEFORE UPDATE OR DELETE` trigger (allow status transition strictly `created -> verified/failed`? Better: store `payment_attempts` OR allow one-time finalization while `ledger_entries` & verified `payments` block ALL edits/deletes) | **Proposed Default:** keep `payments` strictly append-only via `payment_orders` + immutable `payments` (created only upon verified settlement or failed log) so no payment row is ever mutated. **[DECISION NEEDED]** |
| `ledger_entries` | `CHECK (amount_paise > 0)` + `BEFORE UPDATE OR DELETE` trigger raising exception | Guarantees immutable financial ledger; corrections MUST insert a new `adjustment` row referencing `adjusted_entry_id` with `adjustment_reason`. |
| `facility_bookings` | Row lock on `facilities` row + overlap query inside `SERIALIZABLE` / `READ COMMITTED` transaction + optional `EXCLUDE USING gist` on `(facility_id, tstzrange)` for exclusive facilities | Prevents double-booking and overbooking under concurrent requests. |
| `parking_allocations` | Partial `UNIQUE (slot_id) WHERE is_active = TRUE` | Physically prevents double-allocating the same parking slot. |
| `poll_participation` | `PRIMARY KEY (poll_id, flat_id)` | Enforces strictly one vote per flat. |
| `poll_ballots` | **No `user_id` or `flat_id` column, no timestamp** | Structural anonymity: even database inspection or reports cannot link a flat to its vote choice. |
| `event_registrations` | Partial `UNIQUE (event_id, user_id) WHERE status = 'registered'` + transaction lock on `events` row | Prevents duplicate registration and over-capacity. |
| `staff` | FK RESTRICT on `staff_attendance`, `staff_salary_payments`, `complaints.assigned_staff_id`, `domestic_help_logs` | Enforces safe deletion: permanent delete succeeds ONLY when zero history rows exist. |
| `flat_residencies` | Partial `UNIQUE (flat_id) WHERE is_active = TRUE AND is_billing_contact = TRUE` | Guarantees exactly one active billing contact per occupied flat. |
| `webhook_events` | `UNIQUE (provider, event_id)` | Makes Razorpay webhook processing strictly idempotent. |

---

## 5. Seed Demo Data Strategy (`is_demo = true`)

- **Apartment:** Green Meadows Residency
- **Blocks:** A, B, C (4 floors × 4 flats per floor = **48 flats** total, dynamically calculated)
- **Users:** Ananya Rao (Management), Ramesh Kumar (Security), Priya Sharma (A-101, owner), Arjun Nair (B-202, tenant), Meera Iyer (C-303, owner)
- **Staff:** Lakshmi (maid — domestic help), Suresh (electrician), Manju (plumber)
- **Facilities:** Clubhouse, Gym, Badminton Court
- **Parking:** 60 slots (`P-001`–`P-060`)
- All emails use `@example.com`; phone numbers are fictional placeholders; demo passwords come strictly from `.env` (`DEMO_MANAGEMENT_PASSWORD`, `DEMO_SECURITY_PASSWORD`, `DEMO_RESIDENT_PASSWORD`). Every seeded row is clearly tagged `is_demo = true` so the UI displays a `"Demo data"` badge.
